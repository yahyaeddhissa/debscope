"""Residual configuration files of removed-but-not-purged packages (dpkg ``rc``)."""

import os
import stat
import subprocess
from collections.abc import Iterable

from debscope.core.models import ResidualPackage

# One "<status>\t<package>" line per package, followed by its conffiles. dpkg
# prints each conffile on its own line starting with a space, which is how the
# parser tells them apart from package lines.
DPKG_QUERY_FORMAT = "${Status}\t${binary:Package}\n${Conffiles}\n"
CONFFILE_FLAGS = frozenset({"obsolete", "remove-on-upgrade", "newconffile"})


def query_residual_packages() -> list[ResidualPackage]:
    """Run dpkg-query and return packages in the ``config-files`` state, sorted by name."""
    result = subprocess.run(
        ["dpkg-query", "-W", "-f", DPKG_QUERY_FORMAT],
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    residuals = []
    for name, conffiles in parse_dpkg_query(result.stdout).items():
        size, partial = measure_files(conffiles)
        residuals.append(ResidualPackage(name, tuple(conffiles), size, partial))
    return sorted(residuals, key=lambda residual: residual.name)


def parse_dpkg_query(output: str) -> dict[str, list[str]]:
    """Map each ``config-files`` package to its conffile paths."""
    residual: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in output.splitlines():
        if not line.strip():
            continue
        if line.startswith(" "):
            if current is not None:
                current.append(_conffile_path(line))
            continue
        status, _, name = line.partition("\t")
        is_residual = status.split()[-1:] == ["config-files"]
        current = residual.setdefault(name, []) if is_residual else None
    return residual


def _conffile_path(line: str) -> str:
    """Extract the path from ``" /etc/foo.conf <md5> [flags...]"``.

    The path may contain spaces, so we strip the known trailing flags and the
    md5 sum from the right instead of splitting from the left.
    """
    tokens = line.strip().split(" ")
    while len(tokens) > 2 and tokens[-1] in CONFFILE_FLAGS:
        tokens.pop()
    return " ".join(tokens[:-1]) if len(tokens) > 1 else tokens[0]


def measure_files(paths: Iterable[str]) -> tuple[int, bool]:
    """Sum the sizes of regular files that still exist.

    Returns:
        ``(total_bytes, is_partial)``; *is_partial* is True when a file could
        not be inspected, e.g. inside a root-only directory.
    """
    total = 0
    partial = False
    for path in paths:
        try:
            info = os.lstat(path)
        except FileNotFoundError:
            continue
        except OSError:
            partial = True
            continue
        if stat.S_ISREG(info.st_mode):
            total += info.st_size
    return total, partial
