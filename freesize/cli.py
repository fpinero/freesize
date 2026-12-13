"""Command line entry point."""

from __future__ import annotations

import argparse
import shutil
import sys
from collections.abc import Sequence

from freesize import __version__
from freesize.core import collect
from freesize.platforms import UnsupportedPlatformError
from freesize.render import render, should_use_color, supports_unicode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="freesize",
        description=(
            "Show total, used and free space of the connected drives, "
            "starting with the drive of the current directory."
        ),
    )
    parser.add_argument(
        "-a",
        "--all",
        action="store_true",
        help="include system, virtual and network volumes",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="disable colors (also honored: the NO_COLOR environment variable)",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    stream = sys.stdout

    try:
        volumes, current = collect(include_all=args.all)
    except UnsupportedPlatformError as exc:
        print(f"freesize: {exc}", file=sys.stderr)
        return 2

    if not volumes:
        print("freesize: no drives found", file=sys.stderr)
        return 1

    isatty = stream.isatty()
    table = render(
        volumes,
        current,
        unicode=supports_unicode(stream),
        color=should_use_color(stream, no_color_flag=args.no_color),
        max_width=shutil.get_terminal_size().columns if isatty else None,
    )
    print(table, file=stream)
    return 0
