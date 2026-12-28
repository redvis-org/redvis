"""Calculate the financial statements."""

from collections.abc import Iterable
from decimal import Decimal

from redvis.accounting.books import Books
from redvis.tables import Row


def _totals(books: Books, statement: str, rows: Iterable[Row]) -> dict[str, Decimal]:
    """Add up the amounts of each account that belongs to a statement.

    Args:
        books: The books, which say what statement each account belongs to.
        statement: The statement, "balance" or "income".
        rows: Rows with an account and an amount.

    Returns:
        Dict mapping account number to total, sorted by account number. Accounts
        whose total is zero are left out.
    """
    totals = {
        account.get("number", str): Decimal(0)
        for account in books.accounts
        if account.get("statement", str) == statement
    }
    for row in rows:
        account_number = row.get("account", str)
        if account_number in totals:
            totals[account_number] += row.get("amount", Decimal)
    return {number: total for number, total in sorted(totals.items()) if total != 0}


def income_statement(books: Books) -> dict[str, Decimal]:
    """Return the total of the period's lines for each income statement account.

    Args:
        books: The books of the period.

    Returns:
        Dict mapping account number to total, as for ``_totals``.
    """
    return _totals(books, "income", books.lines)


def balance_sheet(books: Books) -> dict[str, Decimal]:
    """Return the closing balance of each balance sheet account.

    Args:
        books: The books of the period, with the opening balance sheet if any.

    Returns:
        Dict mapping account number to balance, as for ``_totals``.
    """
    return _totals(books, "balance", [*books.opening, *books.lines])
