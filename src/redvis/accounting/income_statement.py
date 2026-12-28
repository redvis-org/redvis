"""Calculate the income statement."""

from decimal import Decimal

from redvis.accounting.books import Books


def income_statement(books: Books) -> dict[str, Decimal]:
    """Add up the lines of each account that belongs to the income statement.

    Args:
        books: The books of the period.

    Returns:
        Dict mapping account number to total, sorted by account number. Accounts
        whose total is zero are left out.
    """
    totals = {
        account.get("number", str): Decimal(0)
        for account in books.accounts
        if account.get("statement", str) == "income"
    }
    for line in books.lines:
        account_number = line.get("account", str)
        if account_number in totals:
            totals[account_number] += line.get("amount", Decimal)
    return {number: total for number, total in sorted(totals.items()) if total != 0}
