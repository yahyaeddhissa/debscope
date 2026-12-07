"""Argument parsing and dispatch for debscope-cli."""

import argparse
import sys

from debscope import __version__
from debscope.cli import commands
from debscope.cli.render import emit
from debscope.core.settings import load_settings
from debscope.core.snapshot import SystemSnapshot, build_snapshot
from debscope.i18n import _


def build_parser() -> argparse.ArgumentParser:
    """Create the parser; each subcommand stores its handler in ``args.handler``."""
    parser = argparse.ArgumentParser(
        prog="debscope-cli",
        description=_("Audit installed Debian packages."),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--json", action="store_true", help=_("print machine-readable JSON"))
    parser.add_argument(
        "-v", "--verbose", action="store_true", help=_("report loading progress on stderr")
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    footprint = subparsers.add_parser(
        "footprint", help=_("direct size vs. true footprint (space actually freed)")
    )
    footprint.add_argument("packages", nargs="*", help=_("show details for these packages"))
    footprint.add_argument("--top", type=int, default=20, help=_("rows to list (default: 20)"))
    footprint.add_argument("--sort", choices=["exclusive", "direct"], default="exclusive")
    footprint.set_defaults(handler=commands.footprint)

    why = subparsers.add_parser("why", help=_("why is this package installed?"))
    why.add_argument("package")
    why.add_argument("--max", type=int, default=5, help=_("maximum chains (default: 5)"))
    why.set_defaults(handler=commands.why)

    simple_commands = {
        "orphans": (_("auto-installed packages nothing depends on"), commands.orphans),
        "thirdparty": (_("packages from non-official or no repositories"), commands.thirdparty),
        "residual": (_("removed packages with leftover config files"), commands.residual),
    }
    for name, (help_text, handler) in simple_commands.items():
        subparsers.add_parser(name, help=help_text).set_defaults(handler=handler)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run debscope-cli and return the process exit code."""
    args = build_parser().parse_args(argv)

    def report(message: str) -> None:
        if args.verbose:
            print(f"… {message}", file=sys.stderr)

    def load_snapshot() -> SystemSnapshot:
        return build_snapshot(load_settings(), progress=report)

    try:
        result = args.handler(load_snapshot, args)
    except commands.CliError as error:
        print(f"debscope-cli: {error}", file=sys.stderr)
        return 1
    emit(result, args.json)
    return 0
