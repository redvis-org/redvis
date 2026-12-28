"""Read and write CSV files that follow a table definition.

The definitions are in ``schemas/``, here and in the packages of country packs.
They are standard Table Schemas. Only the parts of the standard that
they use are supported; anything else in a definition raises an exception.
"""

import csv
import io
import json
import re
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from datetime import date as Date
from decimal import Decimal
from importlib.resources import files
from pathlib import Path
from typing import Any, TypeVar

from redvis.errors import Error, Note

Value = str | int | Decimal | Date | None
T = TypeVar("T", str, int, Decimal, Date)


@dataclass(frozen=True)
class Field:
    """A column of a table."""

    name: str
    type: str
    required: bool = False
    minimum: int | None = None
    enum: tuple[str, ...] | None = None


@dataclass(frozen=True)
class Link:
    """Columns whose values must exist in another table."""

    fields: tuple[str, ...]
    table: str
    table_fields: tuple[str, ...]


@dataclass(frozen=True)
class Schema:
    """The definition of a table."""

    name: str
    fields: tuple[Field, ...]
    key: tuple[str, ...]
    links: tuple[Link, ...]

    @property
    def columns(self) -> list[str]:
        """The names of the columns, in order."""
        return [field.name for field in self.fields]


@dataclass(frozen=True)
class Row:
    """A row that follows the definition of its table, and where it is."""

    path: Path
    line: int
    values: dict[str, Value]

    def get(self, name: str, kind: type[T]) -> T:
        """Return the value of a column that always has one.

        Args:
            name: Name of the column.
            kind: Type of the column.

        Returns:
            The value.

        Raises:
            TypeError: If the value is missing or has another type.
        """
        value = self.values[name]
        if not isinstance(value, kind):
            raise TypeError(f"{name} is {value!r}, not {kind.__name__}")
        return value

    def key(self, fields: Iterable[str]) -> tuple[Value, ...]:
        """Return the values of several columns."""
        return tuple(self.values[name] for name in fields)

    def error(self, message: str, note: Note | None = None) -> Error:
        """Return an error that points at this row."""
        return Error(self.path, self.line, message, note)

    def note(self, message: str) -> Note:
        """Return a note that points at this row."""
        return Note(self.path, self.line, message)


@dataclass(frozen=True)
class Table:
    """The rows of all the files that make up a table."""

    schema: Schema
    rows: list[Row]


def _load_field(definition: dict[str, Any]) -> Field:
    constraints = definition.get("constraints", {})
    unknown = constraints.keys() - {"required", "minimum", "enum"}
    if (
        unknown
        or definition["type"] not in _PARSERS
        or ("minimum" in constraints and definition["type"] != "integer")
    ):
        raise ValueError(f"Unsupported field definition: {definition}")
    enum = constraints.get("enum")
    return Field(
        name=definition["name"],
        type=definition["type"],
        required=constraints.get("required", False),
        minimum=constraints.get("minimum"),
        enum=None if enum is None else tuple(enum),
    )


def load_schema(name: str, package: str = "redvis") -> Schema:
    """Load the definition of a table.

    Args:
        name: Name of the table, e.g. "entries".
        package: The package that defines the table.

    Returns:
        The definition from ``schemas/<name>.json`` in the package.

    Raises:
        ValueError: If the definition uses something that is not supported.
    """
    path = files(package) / "schemas" / f"{name}.json"
    definition = json.loads(path.read_text(encoding="utf-8"))
    unknown = definition.keys() - {"$schema", "fields", "primaryKey", "foreignKeys"}
    if unknown:
        raise ValueError(f"Unsupported in {name}: {unknown}")
    return Schema(
        name=name,
        fields=tuple(map(_load_field, definition["fields"])),
        key=tuple(definition.get("primaryKey", ())),
        links=tuple(
            Link(
                fields=tuple(foreign_key["fields"]),
                table=foreign_key["reference"]["resource"],
                table_fields=tuple(foreign_key["reference"]["fields"]),
            )
            for foreign_key in definition.get("foreignKeys", [])
        ),
    )


def _parse_integer(text: str) -> int:
    if not re.fullmatch(r"-?[0-9]+", text):
        raise ValueError(f"{text!r} is not a whole number")
    return int(text)


def _parse_number(text: str) -> Decimal:
    if not re.fullmatch(r"-?[0-9]+(\.[0-9]{1,2})?", text):
        raise ValueError(f"{text!r} is not a number with at most two decimals")
    return Decimal(text)


def parse_date(text: str) -> Date:
    """Parse a date.

    Args:
        text: The date, in the form YYYY-MM-DD.

    Returns:
        The date.

    Raises:
        ValueError: If the text is anything else.
    """
    # Date.fromisoformat also accepts other forms, such as 20260128.
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        try:
            return Date.fromisoformat(text)
        except ValueError:
            pass
    raise ValueError(f"{text!r} is not a date (YYYY-MM-DD)")


_PARSERS: dict[str, Callable[[str], Value]] = {
    "string": str,
    "integer": _parse_integer,
    "number": _parse_number,
    "date": parse_date,
}


def _parse_value(text: str, field: Field) -> Value:
    if text == "":
        if field.required:
            raise ValueError("missing")
        return None
    value = _PARSERS[field.type](text)
    if (
        field.minimum is not None
        and isinstance(value, int)
        and value < field.minimum
    ):
        raise ValueError(f"{text} is less than {field.minimum}")
    if field.enum is not None and value not in field.enum:
        raise ValueError(f"{text!r} is not one of: {', '.join(field.enum)}")
    return value


def _parse_row(
    cells: list[str], schema: Schema, path: Path, line: int, errors: list[Error]
) -> Row | None:
    """Parse one row. Adds any errors to ``errors`` and then returns None."""
    if len(cells) != len(schema.fields):
        message = f"expected {len(schema.fields)} columns, found {len(cells)}"
        errors.append(Error(path, line, message))
        return None
    values: dict[str, Value] = {}
    for field, text in zip(schema.fields, cells):
        try:
            values[field.name] = _parse_value(text, field)
        except ValueError as e:
            errors.append(Error(path, line, f"{field.name}: {e}"))
    return Row(path, line, values) if len(values) == len(schema.fields) else None


def _read_file(schema: Schema, path: Path, errors: list[Error]) -> Iterator[Row]:
    """Yield the correct rows of a file. Adds any errors to ``errors``."""
    line = 1
    try:
        # utf-8-sig also reads UTF-8 without the byte order mark some programs add.
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, strict=True)
            if next(reader, []) != schema.columns:
                message = f"expected the header {','.join(schema.columns)}"
                errors.append(Error(path, line, message))
                return
            # A quoted value can span lines, so a row starts after the last one ended.
            line = reader.line_num + 1
            for cells in reader:
                row = _parse_row(cells, schema, path, line, errors)
                if row is not None:
                    yield row
                line = reader.line_num + 1
    except OSError as e:
        errors.append(Error(path, None, e.strerror or str(e)))
    except UnicodeDecodeError:
        errors.append(Error(path, None, "not a UTF-8 file"))
    except csv.Error as e:
        errors.append(Error(path, line, str(e)))


def _describe(fields: Iterable[str], values: Iterable[Value]) -> str:
    return ", ".join(f"{field} {value}" for field, value in zip(fields, values))


def read_table(
    name: str, paths: Iterable[Path], errors: list[Error], package: str = "redvis"
) -> Table:
    """Read a table and check it against its definition.

    Args:
        name: Name of the table, e.g. "entries".
        paths: The files that together make up the table.
        errors: List that every error found is added to.
        package: The package that defines the table.

    Returns:
        The table, without the rows that have errors.
    """
    schema = load_schema(name, package)
    rows: list[Row] = []
    seen_files: set[Path] = set()
    for path in paths:
        if path.resolve() in seen_files:
            errors.append(Error(path, None, "file given more than once"))
            continue
        seen_files.add(path.resolve())
        rows.extend(_read_file(schema, path, errors))

    if schema.key:
        first: dict[tuple[Value, ...], Row] = {}
        for row in rows:
            key = row.key(schema.key)
            other = first.setdefault(key, row)
            if other is not row:
                what = _describe(schema.key, key)
                note = other.note("first used here")
                errors.append(row.error(f"{what} is already used", note))
    return Table(schema, rows)


def check_links(tables: Iterable[Table]) -> list[Error]:
    """Check that the rows that tables refer to exist.

    Args:
        tables: The tables, including every table that they refer to.

    Returns:
        The errors found.
    """
    tables = list(tables)
    # Several tables can have the same name, such as two balance sheets, but not
    # the tables that others refer to.
    by_name = {table.schema.name: table for table in tables}
    errors: list[Error] = []
    for table in tables:
        for link in table.schema.links:
            known = {row.key(link.table_fields) for row in by_name[link.table].rows}
            for row in table.rows:
                key = row.key(link.fields)
                if key not in known:
                    what = _describe(link.fields, key)
                    errors.append(row.error(f"{what} not found in {link.table}"))
    return errors


def format_table(name: str, rows: Iterable[Sequence[str]]) -> str:
    """Return a table as the contents of a CSV file.

    Args:
        name: Name of the table, e.g. "income_statement".
        rows: The values of each row, in the order of the table's columns.

    Returns:
        The header and the rows, with the line endings of RFC 4180 (CRLF).
    """
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(load_schema(name).columns)
    writer.writerows(rows)
    return output.getvalue()
