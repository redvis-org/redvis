"""Read the books of a period and check that they are correct."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date as Date
from decimal import Decimal
from pathlib import Path

from redvis.errors import Error, RedvisError
from redvis.tables import Row, Value, check_links, read_table


@dataclass(frozen=True)
class Books:
    """The accounts, entries and lines of a period, free from errors."""

    accounts: list[Row]
    entries: list[Row]
    lines: list[Row]


def _check_entries(books: Books, begin: Date, end: Date) -> list[Error]:
    """Check that entries are within the period, have lines and sum to zero."""
    sums: dict[tuple[Value, ...], Decimal] = {}
    for line in books.lines:
        key = line.key(("series", "number"))
        sums[key] = sums.get(key, Decimal(0)) + line.get("amount", Decimal)

    errors: list[Error] = []
    for entry in books.entries:
        date = entry.get("date", Date)
        if not begin <= date <= end:
            errors.append(entry.error(f"date {date} is not within {begin} to {end}"))
        name = f"entry {entry.get('series', str)} {entry.get('number', int)}"
        total = sums.get(entry.key(("series", "number")))
        if total is None:
            errors.append(entry.error(f"{name} has no lines"))
        elif total != 0:
            errors.append(entry.error(f"{name} sums to {total:.2f}, not zero"))
    return errors


def read_books(
    accounts: Path,
    entries: Iterable[Path],
    lines: Iterable[Path],
    *,
    begin: Date,
    end: Date,
) -> Books:
    """Read the books of a period.

    Args:
        accounts: The accounts file.
        entries: The files that make up the entries table.
        lines: The files that make up the lines table.
        begin: First day of the period.
        end: Last day of the period.

    Returns:
        The books, free from errors.

    Raises:
        RedvisError: If there is any error in the files.
    """
    errors: list[Error] = []
    tables = [
        read_table("accounts", [accounts], errors),
        read_table("entries", entries, errors),
        read_table("lines", lines, errors),
    ]
    # Checks between tables would only repeat errors that are already found.
    if errors:
        raise RedvisError(errors)

    books = Books(*(table.rows for table in tables))
    errors = check_links(tables) + _check_entries(books, begin, end)
    if errors:
        raise RedvisError(errors)
    return books
