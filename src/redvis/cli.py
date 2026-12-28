"""Command-line interface: ``redvis <group> <command>``."""

import argparse
from collections.abc import Sequence

from redvis import __version__
from redvis.accounting import commands as accounting
from redvis.countries.sweden import commands as sweden
from redvis.errors import RedvisError
from redvis.options import print_diagnostics

_COUNTRY_PACKS = [sweden]


def build_parser() -> argparse.ArgumentParser:
    """Return the parser for the whole command line."""
    parser = argparse.ArgumentParser(
        prog="redvis",
        description="Plain text accounting, with country packs.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    groups = parser.add_subparsers(dest="group", metavar="<group>")
    for group in [accounting, *_COUNTRY_PACKS]:
        group.add_commands(groups)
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
        print_diagnostics(e.diagnostics)
        return 1
    return 0
