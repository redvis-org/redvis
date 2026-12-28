"""Sphinx directive that documents a redvis table from its definition."""

import json
from importlib.resources import files
from pathlib import Path
from typing import Any, ClassVar

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxDirective
from sphinx.util.typing import ExtensionMetadata

TYPES = {
    "string": "text",
    "integer": "whole number",
    "number": "number",
    "date": "date (YYYY-MM-DD)",
}


def _code(names: list[str], separator: str = " and ") -> str:
    *first, last = [f"`{name}`" for name in names]
    return separator.join([", ".join(first), last] if first else [last])


def _rule(name: str, value: bool | int | list[str]) -> str:
    match name, value:
        case "required", bool():
            return "required" if value else ""
        case "minimum", int():
            return f"at least {value}"
        case "enum", list():
            return _code(value, " or ")
        case _:
            raise ValueError(f"No documentation for constraint {name!r}")


def _row(field: dict[str, Any]) -> str:
    rules = [_rule(*item) for item in field.get("constraints", {}).items()]
    cells = [
        f"`{field['name']}`",
        TYPES[field["type"]],
        ", ".join(filter(None, rules)),
        field["description"],
        f"`{field['example']}`",
    ]
    return "| " + " | ".join(cell.replace("|", r"\|") for cell in cells) + " |"


def to_markdown(schema: dict[str, Any]) -> str:
    """Describe a Table Schema as a Markdown table followed by its key rules."""
    lines = [
        "| Column | Type | Rules | Description | Example |",
        "| --- | --- | --- | --- | --- |",
        *map(_row, schema["fields"]),
        "",
    ]
    if key := schema.get("primaryKey"):
        together = "The combination of " if len(key) > 1 else ""
        lines.append(f"- {together}{_code(key)} must be unique.")
    for foreign_key in schema.get("foreignKeys", []):
        reference = foreign_key["reference"]
        lines.append(
            f"- {_code(foreign_key['fields'])} must match "
            f"{_code(reference['fields'])} in `{reference['resource']}`."
        )
    return "\n".join(lines)


class TableSchema(SphinxDirective):
    """Document the table named by the argument.

    The ``package`` option is the package that defines it, by default ``redvis``.
    """

    required_arguments = 1
    option_spec: ClassVar[dict[str, Any]] = {"package": directives.unchanged_required}

    def run(self) -> list[nodes.Node]:
        """Return the generated documentation."""
        package = files(self.options.get("package", "redvis"))
        path = Path(str(package / "schemas" / f"{self.arguments[0]}.json"))
        self.env.note_dependency(str(path))
        schema = json.loads(path.read_text(encoding="utf-8"))
        return self.parse_text_to_nodes(to_markdown(schema))


def setup(app: Sphinx) -> ExtensionMetadata:
    """Register the directive."""
    app.add_directive("table_schema", TableSchema)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
