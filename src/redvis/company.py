"""Read the details of the company that the files are about."""

from pathlib import Path

from redvis.errors import Error
from redvis.tables import Row, read_table


def read_company(path: Path, errors: list[Error]) -> Row | None:
    """Read the company file, which has exactly one row.

    Args:
        path: The company file.
        errors: List that every error found is added to.

    Returns:
        The company, or None if there is an error.
    """
    errors_before = len(errors)
    rows = read_table("company", [path], errors).rows
    if len(errors) > errors_before:
        return None
    if len(rows) != 1:
        errors.append(Error(path, None, f"expected one company, found {len(rows)}"))
        return None
    return rows[0]
