"""'Why is this installed?' reverse-dependency tracer."""

from collections import deque

from debscope.core.graph import PackageGraph
from debscope.core.models import DependencyChain, DepKind

DEFAULT_MAX_CHAINS = 5

# For each visited package: the package one step closer to the target, and the
# kind of edge between them. None marks the target itself.
_ParentMap = dict[str, tuple[str, DepKind] | None]


def why_installed(
    graph: PackageGraph, target: str, max_chains: int = DEFAULT_MAX_CHAINS
) -> list[DependencyChain]:
    """Return the shortest chains from root packages to *target*.

    Roots are manual, Essential or Protected packages, mirroring APT's autoremove.
    Breadth-first search over reverse edges finds each root at its minimal
    distance, so chains come out shortest first. The search does not continue
    past a root: it already explains everything below it. Among equally short
    options, Depends edges are preferred over weaker ones.

    Returns:
        One chain per distinct root, at most *max_chains*. A root target
        yields a single one-element chain; an orphan yields none.

    Raises:
        KeyError: If *target* is not installed.
    """
    if graph.package(target).is_root:
        return [DependencyChain((target,), ())]

    parents: _ParentMap = {target: None}
    queue = deque([target])
    chains: list[DependencyChain] = []
    while queue and len(chains) < max_chains:
        name = queue.popleft()
        for dependent, kind in _strongest_first(graph, name):
            if dependent in parents:
                continue
            parents[dependent] = (name, kind)
            if graph.package(dependent).is_root:
                chains.append(_build_chain(dependent, parents))
            else:
                queue.append(dependent)
    return chains[:max_chains]


def _strongest_first(graph: PackageGraph, name: str) -> list[tuple[str, DepKind]]:
    return sorted(graph.dependents(name).items(), key=lambda item: (item[1].value, item[0]))


def _build_chain(root: str, parents: _ParentMap) -> DependencyChain:
    """Follow parent links from a root down to the target."""
    packages = [root]
    kinds: list[DepKind] = []
    link = parents[root]
    while link is not None:
        child, kind = link
        packages.append(child)
        kinds.append(kind)
        link = parents[child]
    return DependencyChain(tuple(packages), tuple(kinds))
