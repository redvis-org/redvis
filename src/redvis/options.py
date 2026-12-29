"""Command-line options and output that several commands share."""

import argparse
import sys
from collections.abc import Iterable
from datetime import date as Date
from pathlib import Path

from redvis.accounting.books import Sources
from redvis.errors import Diagnostic, Error, RedvisError
from redvis.tables import parse_date


def date(text: str) -> Date:
    """Parse a date option. Meant as the ``type`` of an argument."""
    try:
        return parse_date(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from e


def add_books_args(parser: argparse.ArgumentParser) -> None:
    """Add the arguments that say which books to read."""
    parser.add_argument(
        "--begin",
        required=True,
        type=date,
        metavar="DATE",
        help="First day of the period (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--end",
        required=True,
        type=date,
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
    parser.add_argument(
        "--documents",
        type=Path,
        nargs="+",
        default=[],
        metavar="FILE",
        help="Documents files, if there are any. Every document must exist.",
    )


def add_opening_arg(parser: argparse.ArgumentParser) -> None:
    """Add the argument for the opening balance sheet."""
    parser.add_argument(
        "--opening",
        type=Path,
        metavar="FILE",
        help="Balance sheet file at the start of the period. Leave it out for a new "
        "business.",
    )


def add_output_arg(parser: argparse.ArgumentParser, what: str) -> None:
    """Add the argument for the output file.

    Args:
        parser: The parser of the command.
        what: What the file is, with a capital letter, e.g. "Balance sheet".
    """
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        metavar="FILE",
        help=f"{what} file to write (default: stdout).",
    )


def sources_from(args: argparse.Namespace) -> Sources:
    """Return the books that the arguments say, whichever of them the command has."""
    return Sources(
        begin=args.begin,
        end=args.end,
        accounts=args.accounts,
        entries=args.entries,
        lines=args.lines,
        documents=args.documents,
        opening=getattr(args, "opening", None),
        previous_opening=getattr(args, "previous_opening", None),
        previous_income=getattr(args, "previous_income", None),
    )


def print_diagnostics(diagnostics: Iterable[Diagnostic]) -> None:
    """Print errors and warnings to stderr."""
    for diagnostic in diagnostics:
        print(diagnostic, file=sys.stderr)


def write_output(content: bytes, path: Path | None) -> None:
    """Write the finished output to a file, or to stdout if there is no path.

    Raises:
        RedvisError: If the file cannot be written.
    """
    if path is None:
        sys.stdout.buffer.write(content)
        return
    try:
        path.write_bytes(content)
    except OSError as e:
        raise RedvisError([Error(path, None, e.strerror or str(e))]) from e
