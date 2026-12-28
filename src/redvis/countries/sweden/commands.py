"""The ``redvis sweden`` commands."""

import argparse
from datetime import date as Date
from pathlib import Path

from redvis.accounting.books import read_books
from redvis.company import read_company
from redvis.countries.sweden.sie import make_sie
from redvis.errors import Error, RedvisError
from redvis.options import (
    add_books_args,
    add_opening_arg,
    add_output_arg,
    date,
    print_diagnostics,
    sources_from,
    write_output,
)
from redvis.tables import read_table


def _sie(args: argparse.Namespace) -> None:
    if (args.opening is None) != (args.previous_income is None):
        args.parser.error("--opening and --previous-income must be given together")
    if args.opening is None and (args.previous_opening or args.previous_begin):
        args.parser.error("--previous-opening and --previous-begin need --opening")
    if args.previous_begin is not None and args.previous_begin >= args.begin:
        args.parser.error("--previous-begin must be before --begin")

    errors: list[Error] = []
    company = read_company(args.company, errors)
    sru_codes = read_table(
        "sru_codes",
        [] if args.sru_codes is None else [args.sru_codes],
        errors,
        package="redvis.countries.sweden",
    )
    books = read_books(sources_from(args), related=[sru_codes], errors=errors)
    if company is None:
        raise RedvisError(errors)
    print_diagnostics(books.warnings)
    content = make_sie(
        books,
        company,
        sru_codes.rows,
        previous_begin=args.previous_begin,
        generated=Date.today(),
    )
    write_output(content, args.output)


def add_commands(groups: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    """Add the group and its commands to the command line."""
    group = groups.add_parser("sweden", help="Commands that are specific to Sweden.")
    commands = group.add_subparsers(dest="command", metavar="<command>")

    command = commands.add_parser(
        "sie",
        help="Export the books of a financial year to a SIE file.",
        description="Export the books of a financial year to a SIE file of type 4: the "
        "accounts, balances and results, and all entries. To include the year before, "
        "give both --opening and --previous-income.",
    )
    add_books_args(command)
    add_opening_arg(command)
    command.add_argument(
        "--previous-income",
        type=Path,
        metavar="FILE",
        help="Income statement file of the year before.",
    )
    command.add_argument(
        "--previous-opening",
        type=Path,
        metavar="FILE",
        help="Balance sheet file at the start of the year before.",
    )
    command.add_argument(
        "--previous-begin",
        type=date,
        metavar="DATE",
        help="First day of the year before (default: one year before --begin).",
    )
    command.add_argument(
        "--company", required=True, type=Path, metavar="FILE", help="Company file."
    )
    command.add_argument(
        "--sru-codes", type=Path, metavar="FILE", help="SRU codes file."
    )
    add_output_arg(command, "SIE")
    command.set_defaults(run=_sie, parser=command)
