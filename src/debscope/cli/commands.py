"""Implementation of each debscope-cli subcommand."""

import argparse
from collections.abc import Callable

from debscope.cli.render import CommandResult, table
from debscope.core.models import DependencyChain, DepKind, OriginKind
from debscope.core.residual import query_residual_packages
from debscope.core.snapshot import SystemSnapshot
from debscope.core.units import format_size
from debscope.i18n import _

SnapshotLoader = Callable[[], SystemSnapshot]


class CliError(Exception):
    """A user-facing error, printed without a traceback."""


def _require_installed(snapshot: SystemSnapshot, name: str) -> None:
    if name not in snapshot.graph:
        raise CliError(_("Package is not installed: {name}").format(name=name))


def footprint(load: SnapshotLoader, args: argparse.Namespace) -> CommandResult:
    """Show the largest packages, or detailed footprints of the named ones."""
    snapshot = load()
    if args.packages:
        return _footprint_details(snapshot, args.packages)
    return _footprint_top(snapshot, args.top, args.sort)


def _footprint_top(snapshot: SystemSnapshot, limit: int, sort: str) -> CommandResult:
    def sort_key(name: str) -> int:
        sizes = snapshot.footprints.of(name)
        return sizes.exclusive_size if sort == "exclusive" else sizes.direct_size

    rows: list[list[str]] = []
    data: list[dict[str, object]] = []
    for name in sorted(snapshot.graph, key=sort_key, reverse=True)[:limit]:
        package = snapshot.graph.package(name)
        sizes = snapshot.footprints.of(name)
        install_kind = _("auto") if package.is_auto else _("manual")
        direct, exclusive = format_size(sizes.direct_size), format_size(sizes.exclusive_size)
        rows.append([name, package.section, install_kind, direct, exclusive])
        data.append(
            {
                "name": name,
                "section": package.section,
                "auto": package.is_auto,
                "direct_size": sizes.direct_size,
                "exclusive_size": sizes.exclusive_size,
                "exclusive_count": sizes.exclusive_count,
            }
        )
    columns = [_("Package"), _("Section"), _("Install"), _("Direct"), _("True footprint")]
    return CommandResult(table(columns, rows, frozenset({3, 4})), data)


def _footprint_details(snapshot: SystemSnapshot, names: list[str]) -> CommandResult:
    lines: list[str] = []
    data: list[dict[str, object]] = []
    for name in names:
        _require_installed(snapshot, name)
        sizes = snapshot.footprints.of(name)
        members = snapshot.footprints.exclusive_members(name)
        cascade = snapshot.cascade(name)
        exclusive_text = _("{size} ({count} packages)").format(
            size=format_size(sizes.exclusive_size), count=sizes.exclusive_count
        )
        cascade_text = _("{size} (removes {removed}, then orphans {orphaned})").format(
            size=format_size(cascade.total_size),
            removed=len(cascade.removed),
            orphaned=len(cascade.orphaned),
        )
        lines.append(name)
        lines.append("  {:<17}{}".format(_("Direct size:"), format_size(sizes.direct_size)))
        lines.append("  {:<17}{}".format(_("True footprint:"), exclusive_text))
        lines.append("    " + ", ".join(members))
        lines.append("  {:<17}{}".format(_("Cascade:"), cascade_text))
        lines.append("")
        data.append(
            {
                "name": name,
                "direct_size": sizes.direct_size,
                "exclusive_size": sizes.exclusive_size,
                "exclusive_packages": members,
                "cascade_removed": list(cascade.removed),
                "cascade_orphaned": list(cascade.orphaned),
                "cascade_size": cascade.total_size,
            }
        )
    return CommandResult(lines, data)


def why(load: SnapshotLoader, args: argparse.Namespace) -> CommandResult:
    """Explain why a package is installed."""
    snapshot = load()
    name = args.package
    _require_installed(snapshot, name)
    package = snapshot.graph.package(name)
    chains = snapshot.why(name, args.max)
    if package.is_manual:
        lines = [_("{name} was installed manually.").format(name=name)]
    elif package.is_essential or package.is_protected:
        lines = [_("{name} is Essential/Protected; APT always keeps it.").format(name=name)]
    elif package.never_autoremove:
        message = _("{name} matches APT::NeverAutoRemove or is a protected kernel.")
        lines = [message.format(name=name)]
    elif not chains:
        message = _("{name} is not needed by any manual, Essential or Protected package (orphan).")
        lines = [message.format(name=name)]
    else:
        lines = [_("{name} is needed by:").format(name=name)]
        lines += ["  " + format_chain(chain) for chain in chains]
    data = {
        "package": name,
        "manual": package.is_manual,
        "essential": package.is_essential,
        "protected": package.is_protected,
        "never_autoremove": package.never_autoremove,
        "chains": [
            {"packages": list(chain.packages), "kinds": [kind.name.lower() for kind in chain.kinds]}
            for chain in chains
        ],
    }
    return CommandResult(lines, data)


def format_chain(chain: DependencyChain) -> str:
    """Render ``gimp → libgegl →[Recommends] libbabl``; plain arrows mean Depends."""
    text = chain.packages[0]
    for kind, name in zip(chain.kinds, chain.packages[1:], strict=True):
        arrow = " → " if kind is DepKind.DEPENDS else f" →[{kind.name.title()}] "
        text += arrow + name
    return text


def orphans(load: SnapshotLoader, args: argparse.Namespace) -> CommandResult:
    """List auto-installed packages nothing depends on."""
    snapshot = load()
    names = snapshot.orphans()
    result = _package_listing(snapshot, names)
    result.lines.append(_("{count} orphaned packages").format(count=len(names)))
    return result


def thirdparty(load: SnapshotLoader, args: argparse.Namespace) -> CommandResult:
    """List packages from non-official origins, including local/obsolete ones."""
    snapshot = load()
    names = snapshot.third_party()
    result = _package_listing(snapshot, names)
    result.lines.append(_("{count} third-party packages").format(count=len(names)))
    return result


def _package_listing(snapshot: SystemSnapshot, names: list[str]) -> CommandResult:
    """Table of packages sorted by true footprint, largest first."""

    def by_footprint(name: str) -> int:
        return snapshot.footprints.of(name).exclusive_size

    rows: list[list[str]] = []
    data: list[dict[str, object]] = []
    for name in sorted(names, key=by_footprint, reverse=True):
        package = snapshot.graph.package(name)
        sizes = snapshot.footprints.of(name)
        if package.origin_kind is OriginKind.LOCAL:
            origin = _("Local / Obsolete")
        else:
            origin = package.origin_label
        direct, exclusive = format_size(sizes.direct_size), format_size(sizes.exclusive_size)
        rows.append([name, package.version, origin, direct, exclusive])
        data.append(
            {
                "name": name,
                "version": package.version,
                "origin": package.origin_label,
                "origin_kind": package.origin_kind.value,
                "direct_size": sizes.direct_size,
                "exclusive_size": sizes.exclusive_size,
            }
        )
    columns = [_("Package"), _("Version"), _("Origin"), _("Direct"), _("True footprint")]
    return CommandResult(table(columns, rows, frozenset({3, 4})), data)


def residual(load: SnapshotLoader, args: argparse.Namespace) -> CommandResult:
    """List removed packages that still leave configuration files behind."""
    residuals = query_residual_packages()
    rows: list[list[str]] = []
    data: list[dict[str, object]] = []
    for item in residuals:
        size = ("≥ " if item.size_is_partial else "") + format_size(item.size)
        rows.append([item.name, str(len(item.conffiles)), size])
        data.append(
            {
                "name": item.name,
                "conffiles": list(item.conffiles),
                "size": item.size,
                "size_is_partial": item.size_is_partial,
            }
        )
    lines = table([_("Package"), _("Conffiles"), _("Size")], rows, frozenset({1, 2}))
    total = format_size(sum(item.size for item in residuals))
    summary = _("{count} packages, {size} of configuration files")
    lines.append(summary.format(count=len(residuals), size=total))
    if residuals:
        names = " ".join(item.name for item in residuals)
        lines.append(_("Purge with: sudo apt-get purge {names}").format(names=names))
    return CommandResult(lines, data)
