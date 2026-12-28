"""The ``redvis accounting`` commands."""

import argparse
from collections.abc import Callable
from decimal import Decimal

from redvis.accounting.books import Books, read_books
from redvis.accounting.statements import balance_sheet, income_statement
from redvis.options import (
    add_books_args,
    add_opening_arg,
    add_output_arg,
    print_diagnostics,
    sources_from,
    write_output,
)
from redvis.tables import format_table


def _make_statement(
    args: argparse.Namespace,
    name: str,
    calculate: Callable[[Books], dict[str, Decimal]],
) -> None:
    books = read_books(sources_from(args))
    print_diagnostics(books.warnings)
    rows = [(account, f"{total:.2f}") for account, total in calculate(books).items()]
    write_output(format_table(name, rows).encode("utf-8"), args.output)


def _income_statement(args: argparse.Namespace) -> None:
    _make_statement(args, "income_statement", income_statement)


def _balance_sheet(args: argparse.Namespace) -> None:
    _make_statement(args, "balance_sheet", balance_sheet)


def add_commands(groups: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    """Add the group and its commands to the command line."""
    group = groups.add_parser("accounting", help="Accounting commands.")
    commands = group.add_subparsers(dest="command", metavar="<command>")

    command = commands.add_parser(
        "income-statement",
        help="Make the income statement of a period.",
        description="Make the income statement of a period. The output has the total "
        "of each income statement account, except those that are zero.",
    )
    add_books_args(command)
    add_output_arg(command, "Income statement")
    command.set_defaults(run=_income_statement)

    command = commands.add_parser(
        "balance-sheet",
        help="Make the balance sheet at the end of a period.",
        description="Make the balance sheet at the end of a period. The output has the "
        "balance of each balance sheet account, except those that are zero.",
    )
    add_books_args(command)
    add_opening_arg(command)
    add_output_arg(command, "Balance sheet")
    command.set_defaults(run=_balance_sheet)
