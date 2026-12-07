"""System bloat audits over the dependency graph."""

from debscope.core.graph import PackageGraph
from debscope.core.models import OriginKind


def find_orphans(graph: PackageGraph) -> list[str]:
    """Non-root packages (see ``PackageInfo.is_root``) that nothing installed depends on.

    "Depends on" uses the graph's keep kinds, so with APT defaults a package
    only Suggested by something else is not an orphan.
    """
    return sorted(
        package.name
        for package in graph.packages()
        if not package.is_root and not graph.dependents(package.name)
    )


def find_manual(graph: PackageGraph) -> list[str]:
    """Manually installed packages, sorted."""
    return graph.manual_packages()


def find_third_party(graph: PackageGraph) -> list[str]:
    """Packages not from an official origin, including local/obsolete ones."""
    return sorted(package.name for package in graph.packages() if package.is_third_party)


def find_local(graph: PackageGraph) -> list[str]:
    """Packages no configured repository provides (local .deb or obsolete)."""
    return sorted(
        package.name for package in graph.packages() if package.origin_kind is OriginKind.LOCAL
    )
