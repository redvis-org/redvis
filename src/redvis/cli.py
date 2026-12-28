"""Command-line interface: ``redvis <group> <command>``."""

import argparse
import sys
from collections.abc import Iterable, Sequence
from datetime import date as Date
from decimal import Decimal
from pathlib import Path

from redvis import __version__
from redvis.accounting.books import Books, read_books
from redvis.accounting.statements import balance_sheet, income_statement
from redvis.errors import Diagnostic, Error, RedvisError
from redvis.tables import format_table, parse_date


def _date(text: str) -> Date:
    try:
        return parse_date(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from e


def _write_output(text: str, path: Path | None) -> None:
    """Write the finished output to a file, or to stdout if there is no path."""
    content = text.encode("utf-8")
    if path is None:
        sys.stdout.buffer.write(content)
        return
    try:
        path.write_bytes(content)
    except OSError as e:
        raise RedvisError([Error(path, None, e.strerror or str(e))]) from e


def _print_diagnostics(diagnostics: Iterable[Diagnostic]) -> None:
    for diagnostic in diagnostics:
        print(diagnostic, file=sys.stderr)


def _read_books(args: argparse.Namespace, opening: Path | None = None) -> Books:
    """Read the books that the arguments say, and print any warnings."""
    books = read_books(
        args.accounts,
        args.entries,
        args.lines,
        begin=args.begin,
        end=args.end,
        opening=opening,
    )
    _print_diagnostics(books.warnings)
    return books


def _write_statement(name: str, totals: dict[str, Decimal], path: Path | None) -> None:
    rows = [(account, f"{total:.2f}") for account, total in totals.items()]
    _write_output(format_table(name, rows), path)


def _income_statement(args: argparse.Namespace) -> None:
    books = _read_books(args)
    _write_statement("income_statement", income_statement(books), args.output)


def _balance_sheet(args: argparse.Namespace) -> None:
    books = _read_books(args, args.opening)
    _write_statement("balance_sheet", balance_sheet(books), args.output)


def _add_books_args(parser: argparse.ArgumentParser) -> None:
    """Add the arguments that say which books to read."""
    parser.add_argument(
        "--begin",
        required=True,
        type=_date,
        metavar="DATE",
        help="First day of the period (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--end",
        required=True,
        type=_date,
        metavar="DATE",
        help="Last day of the period (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--accounts", required=True, type=Path, metavar="FILE", help="Accounts file."
    )
    parser.add_argument(
        "--entries",
        required=True,
        type=Path,
        nargs="+",
        metavar="FILE",
        help="Entries files. Every entry must be within the period.",
    )
    parser.add_argument(
        "--lines",
        required=True,
        type=Path,
        nargs="+",
        metavar="FILE",
        help="Lines files.",
    )


def _add_output_arg(parser: argparse.ArgumentParser, what: str) -> None:
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        metavar="FILE",
        help=f"{what} file to write (default: stdout).",
    )


def build_parser() -> argparse.ArgumentParser:
    """Return the parser for the whole command line."""
    parser = argparse.ArgumentParser(
        prog="redvis",
        description="Plain text accounting, with country packs.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    groups = parser.add_subparsers(dest="group", metavar="<group>")

    accounting = groups.add_parser("accounting", help="Accounting commands.")
    commands = accounting.add_subparsers(dest="command", metavar="<command>")

    command = commands.add_parser(
        "income-statement",
        help="Make the income statement of a period.",
        description="Make the income statement of a period. The output has the total "
        "of each income statement account, except those that are zero.",
    )
    _add_books_args(command)
    _add_output_arg(command, "Income statement")
    command.set_defaults(run=_income_statement)

    command = commands.add_parser(
        "balance-sheet",
        help="Make the balance sheet at the end of a period.",
        description="Make the balance sheet at the end of a period. The output has the "
        "balance of each balance sheet account, except those that are zero.",
    )
    _add_books_args(command)
    command.add_argument(
        "--opening",
        type=Path,
        metavar="FILE",
        help="Balance sheet file at the start of the period. Leave it out for a new "
        "business.",
    )
    _add_output_arg(command, "Balance sheet")
    command.set_defaults(run=_balance_sheet)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run redvis.

    Args:
        argv: The command-line arguments. Defaults to those of the process.

    Returns:
        The exit code: 0 for success, 1 if there are errors in the files.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.group is None:
        parser.print_help()
        return 0
    if args.command is None:
        parser.parse_args([args.group, "--help"])
    try:
        args.run(args)
    except RedvisError as e:
        _print_diagnostics(e.diagnostics)
        return 1
    return 0
