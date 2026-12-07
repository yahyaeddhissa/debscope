"""Cascade footprint: everything apt would remove along with some targets."""

from collections.abc import Iterable

from debscope.core.graph import PackageGraph
from debscope.core.models import CascadeFootprint, DepKind


def compute_cascade(graph: PackageGraph, targets: Iterable[str]) -> CascadeFootprint:
    """Simulate ``apt-get purge --autoremove`` on the in-memory graph.

    The removal set grows with every dependent whose hard dependency would be
    left without any installed alternative. Then every auto-installed package
    that was needed before, but no longer is, counts as orphaned. Packages that
    were already orphans are not credited to the targets.

    This is computed on demand because the removal closure of low-level
    libraries can cover most of the system.
    """
    removed = _broken_dependents_closure(graph, set(targets))
    orphaned = _newly_orphaned(graph, removed)
    total = sum(graph.package(name).installed_size for name in removed | orphaned)
    return CascadeFootprint(
        removed=tuple(sorted(removed)),
        orphaned=tuple(sorted(orphaned)),
        total_size=total,
    )


def _broken_dependents_closure(graph: PackageGraph, removed: set[str]) -> set[str]:
    pending = list(removed)
    while pending:
        name = pending.pop()
        for dependent, kind in graph.dependents(name).items():
            if kind is not DepKind.DEPENDS or dependent in removed:
                continue
            if _would_break(graph, dependent, removed):
                removed.add(dependent)
                pending.append(dependent)
    return removed


def _would_break(graph: PackageGraph, name: str, removed: set[str]) -> bool:
    """True if some Depends group of *name* has all installed alternatives removed."""
    for group in graph.package(name).hard_dep_groups:
        if group and all(alternative in removed for alternative in group):
            return True
    return False


def _newly_orphaned(graph: PackageGraph, removed: set[str]) -> set[str]:
    roots = graph.root_packages()
    needed_before = graph.reachable_from(roots)
    remaining_roots = [name for name in roots if name not in removed]
    needed_after = graph.reachable_from(remaining_roots, excluded=frozenset(removed))
    return {
        name
        for name in needed_before - needed_after
        if name not in removed and graph.package(name).is_auto
    }
