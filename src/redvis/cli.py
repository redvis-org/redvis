"""Command-line interface: ``redvis <group> <command>``."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from redvis import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="redvis",
        description="Plain text accounting, with country packs.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    groups = parser.add_subparsers(dest="group", metavar="<group>")

    accounting = groups.add_parser("accounting", help="Accounting commands.")
    accounting.add_subparsers(dest="command", metavar="<command>")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.group is None:
        parser.print_help()
        return 0
    if getattr(args, "command", None) is None:
        parser.parse_args([args.group, "--help"])
    return 0
