"""Read the books of a period and check that they are correct."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date as Date
from decimal import Decimal
from pathlib import Path

from redvis.errors import Diagnostic, Error, FileWarning, RedvisError
from redvis.tables import Row, Table, Value, check_links, read_table


@dataclass(frozen=True)
class Sources:
    """The period of some books, and the files they are in."""

    begin: Date
    end: Date
    accounts: Path
    entries: Sequence[Path]
    lines: Sequence[Path]
    documents: Sequence[Path] = ()
    opening: Path | None = None
    previous_opening: Path | None = None
    previous_income: Path | None = None


@dataclass(frozen=True)
class Books:
    """The books of a period, free from errors.

    ``opening`` is the opening balance sheet of the period, ``previous_opening``
    that of the period before, and ``previous_income`` the income statement of the
    period before. They are empty if there are none.
    """

    begin: Date
    end: Date
    accounts: list[Row]
    entries: list[Row]
    lines: list[Row]
    opening: list[Row]
    previous_opening: list[Row]
    previous_income: list[Row]
    warnings: list[Diagnostic]


def _name(entry: Row) -> str:
    return f"entry {entry.get('series', str)} {entry.get('number', int)}"


def _document_path(row: Row) -> Path | None:
    """Return the path to the document that a row names, or None if it has none."""
    document = row.values["document"]
    return None if document is None else row.path.parent / str(document)


def _check_documents(entries: Sequence[Row], documents: Sequence[Row]) -> list[Error]:
    """Check the source documents of entries, and their additional documents."""
    errors: list[Error] = []
    for row in [*entries, *documents]:
        path = _document_path(row)
        if path is not None and not path.is_file():
            errors.append(row.error(f"document {row.values['document']} not found"))

    additional: dict[tuple[Value, ...], list[Row]] = defaultdict(list)
    for document in documents:
        additional[document.key(("series", "number"))].append(document)
    for entry in entries:
        rows = additional.get(entry.key(("series", "number")), [])
        source = _document_path(entry)
        if source is None:
            if rows:
                message = f"{_name(entry)} has additional documents but no source document"
                errors.append(entry.error(message, rows[0].note("additional document here")))
            continue
        for row in rows:
            path = _document_path(row)
            if path is not None and path.resolve() == source.resolve():
                message = (
                    f"document {row.values['document']} is already the source document "
                    f"of {_name(entry)}"
                )
                errors.append(row.error(message, entry.note("source document here")))
    return errors


def _check_entries(
    entries: Iterable[Row], lines: Iterable[Row], begin: Date, end: Date
) -> list[Error]:
    """Check each entry: its date and that its lines sum to zero."""
    sums: dict[tuple[Value, ...], Decimal] = {}
    for line in lines:
        key = line.key(("series", "number"))
        sums[key] = sums.get(key, Decimal(0)) + line.get("amount", Decimal)

    errors: list[Error] = []
    for entry in entries:
        date = entry.get("date", Date)
        if not begin <= date <= end:
            errors.append(entry.error(f"date {date} is not within {begin} to {end}"))
        total = sums.get(entry.key(("series", "number")))
        if total is None:
            errors.append(entry.error(f"{_name(entry)} has no lines"))
        elif total != 0:
            errors.append(entry.error(f"{_name(entry)} sums to {total:.2f}, not zero"))
    return errors


def _check_descriptions(entries: Iterable[Row]) -> list[FileWarning]:
    """Check that each entry has a description."""
    return [
        FileWarning(entry.path, entry.line, f"{_name(entry)} has no description")
        for entry in entries
        if entry.values["description"] is None
    ]


def _check_numbering(entries: Iterable[Row]) -> list[Error]:
    """Check that the numbers of each series start at 1 and have no gaps."""
    by_series: dict[str, list[Row]] = defaultdict(list)
    for entry in entries:
        by_series[entry.get("series", str)].append(entry)

    errors: list[Error] = []
    for series, series_entries in by_series.items():
        expected = 1
        for entry in sorted(series_entries, key=lambda entry: entry.get("number", int)):
            number = entry.get("number", int)
            if number > expected:
                missing = f"{series} {expected}"
                if number - expected > 1:
                    missing += f" to {series} {number - 1}"
                errors.append(entry.error(f"{_name(entry)} follows a gap: no {missing}"))
            expected = number + 1
    return errors


def _check_statement(
    rows: Iterable[Row], accounts: Iterable[Row], statement: str, name: str
) -> list[Error]:
    """Check that a statement has only accounts that belong to it."""
    other_accounts = {
        account.get("number", str)
        for account in accounts
        if account.get("statement", str) != statement
    }
    return [
        row.error(f"account {row.get('account', str)} is not {name} account")
        for row in rows
        if row.get("account", str) in other_accounts
    ]


def _check_sum(path: Path, balance_sheet: Iterable[Row]) -> list[FileWarning]:
    """Check that an opening balance sheet sums to zero."""
    total = sum((row.get("amount", Decimal) for row in balance_sheet), Decimal(0))
    if total == 0:
        return []
    message = f"sums to {total:.2f}, not zero, so that year may not be closed"
    return [FileWarning(path, None, message)]


def read_books(
    sources: Sources,
    *,
    related: Sequence[Table] = (),
    errors: Sequence[Error] = (),
) -> Books:
    """Read the books of a period.

    Args:
        sources: The period, and the files to read.
        related: Other tables, already read, that may refer to the accounts, entries
            or lines. Their links are checked together with the rest.
        errors: Errors already found in other files. They are reported together with
            those in the books.

    Returns:
        The books, free from errors but possibly with warnings.

    Raises:
        RedvisError: If there is any error.
    """
    all_errors = list(errors)
    accounts = read_table("accounts", [sources.accounts], all_errors)
    entries = read_table("entries", sources.entries, all_errors)
    lines = read_table("lines", sources.lines, all_errors)
    documents = read_table("documents", sources.documents, all_errors)

    def read_optional(name: str, path: Path | None) -> Table:
        return read_table(name, [] if path is None else [path], all_errors)

    opening = read_optional("balance_sheet", sources.opening)
    previous_opening = read_optional("balance_sheet", sources.previous_opening)
    previous_income = read_optional("income_statement", sources.previous_income)

    # The other checks would only repeat errors that are already found.
    if all_errors:
        raise RedvisError(all_errors)

    statements = [opening, previous_opening, previous_income]
    diagnostics: list[Diagnostic] = [
        *check_links([accounts, entries, lines, documents, *statements, *related]),
        *_check_entries(entries.rows, lines.rows, sources.begin, sources.end),
        *_check_documents(entries.rows, documents.rows),
        *_check_numbering(entries.rows),
        *_check_descriptions(entries.rows),
    ]
    for path, table in (
        (sources.opening, opening),
        (sources.previous_opening, previous_opening),
    ):
        if path is not None:
            diagnostics += _check_statement(
                table.rows, accounts.rows, "balance", "a balance sheet"
            )
            diagnostics += _check_sum(path, table.rows)
    diagnostics += _check_statement(
        previous_income.rows, accounts.rows, "income", "an income statement"
    )
    if any(isinstance(diagnostic, Error) for diagnostic in diagnostics):
        raise RedvisError(diagnostics)
    return Books(
        begin=sources.begin,
        end=sources.end,
        accounts=accounts.rows,
        entries=entries.rows,
        lines=lines.rows,
        opening=opening.rows,
        previous_opening=previous_opening.rows,
        previous_income=previous_income.rows,
        warnings=diagnostics,
    )
