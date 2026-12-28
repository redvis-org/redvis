"""Read the books of a period and check that they are correct."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date as Date
from decimal import Decimal
from pathlib import Path

from redvis.errors import Diagnostic, Error, FileWarning, RedvisError
from redvis.tables import Row, Table, Value, check_links, read_table


@dataclass(frozen=True)
class Books:
    """The books of a period, free from errors."""

    accounts: list[Row]
    entries: list[Row]
    lines: list[Row]
    opening: list[Row]
    warnings: list[Diagnostic]


def _name(entry: Row) -> str:
    return f"entry {entry.get('series', str)} {entry.get('number', int)}"


def _check_entries(
    entries: Iterable[Row], lines: Iterable[Row], begin: Date, end: Date
) -> list[Error]:
    """Check each entry: its date, its document and that its lines sum to zero."""
    sums: dict[tuple[Value, ...], Decimal] = {}
    for line in lines:
        key = line.key(("series", "number"))
        sums[key] = sums.get(key, Decimal(0)) + line.get("amount", Decimal)

    errors: list[Error] = []
    for entry in entries:
        date = entry.get("date", Date)
        if not begin <= date <= end:
            errors.append(entry.error(f"date {date} is not within {begin} to {end}"))
        document = entry.values["document"]
        if document is not None and not (entry.path.parent / str(document)).is_file():
            errors.append(entry.error(f"document {document} not found"))
        total = sums.get(entry.key(("series", "number")))
        if total is None:
            errors.append(entry.error(f"{_name(entry)} has no lines"))
        elif total != 0:
            errors.append(entry.error(f"{_name(entry)} sums to {total:.2f}, not zero"))
    return errors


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


def _check_balance_sheet(
    path: Path, balance_sheet: Iterable[Row], accounts: Iterable[Row]
) -> list[Diagnostic]:
    """Check that a balance sheet has only balance sheet accounts and sums to zero."""
    income_accounts = {
        account.get("number", str)
        for account in accounts
        if account.get("statement", str) == "income"
    }
    result: list[Diagnostic] = []
    total = Decimal(0)
    for row in balance_sheet:
        total += row.get("amount", Decimal)
        account = row.get("account", str)
        if account in income_accounts:
            result.append(row.error(f"account {account} is not a balance sheet account"))
    if total != 0:
        message = f"sums to {total:.2f}, not zero, so that year may not be closed"
        result.append(FileWarning(path, None, message))
    return result


def read_books(
    accounts: Path,
    entries: Iterable[Path],
    lines: Iterable[Path],
    *,
    begin: Date,
    end: Date,
    opening: Path | None = None,
) -> Books:
    """Read the books of a period.

    Args:
        accounts: The accounts file.
        entries: The files that make up the entries table.
        lines: The files that make up the lines table.
        begin: First day of the period.
        end: Last day of the period.
        opening: The opening balance sheet file, if any.

    Returns:
        The books, free from errors but possibly with warnings.

    Raises:
        RedvisError: If there is any error in the files.
    """
    errors: list[Error] = []
    accounts_table = read_table("accounts", [accounts], errors)
    entries_table = read_table("entries", entries, errors)
    lines_table = read_table("lines", lines, errors)
    tables: list[Table] = [accounts_table, entries_table, lines_table]
    opening_rows: list[Row] = []
    if opening is not None:
        tables.append(read_table("balance_sheet", [opening], errors))
        opening_rows = tables[-1].rows
    # The other checks would only repeat errors that are already found.
    if errors:
        raise RedvisError(errors)

    diagnostics: list[Diagnostic] = [
        *check_links(tables),
        *_check_entries(entries_table.rows, lines_table.rows, begin, end),
        *_check_numbering(entries_table.rows),
    ]
    if opening is not None:
        diagnostics += _check_balance_sheet(opening, opening_rows, accounts_table.rows)
    if any(isinstance(diagnostic, Error) for diagnostic in diagnostics):
        raise RedvisError(diagnostics)
    return Books(
        accounts=accounts_table.rows,
        entries=entries_table.rows,
        lines=lines_table.rows,
        opening=opening_rows,
        warnings=diagnostics,
    )
