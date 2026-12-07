"""Exclusive ("true") footprints via a dominator tree.

Add a virtual root with an edge to every root package (manual, Essential or
Protected, as APT's autoremove treats all three as roots). Package D
*dominates* package N when every path from the root to N passes through D, which
is exactly the case where removing D leaves N with nothing keeping it installed.
So the exclusive footprint of D is the total size of D's subtree in the
dominator tree. A single dominator computation therefore answers the question
for every package at once, instead of running one reachability search per
package (O(N*E)).

Auto-installed packages that no root package reaches (orphans and what they
pull in) would have no dominator. We attach their top-most members to the
virtual root as pseudo-roots so orphans also get a meaningful footprint.
"""

from collections.abc import Mapping, Sequence

from debscope.core.graph import PackageGraph
from debscope.core.models import Footprint

# Debian package names are at least two characters, so "" cannot collide.
VIRTUAL_ROOT = ""


class FootprintIndex:
    """Precomputed footprints for every installed package."""

    def __init__(self, graph: PackageGraph) -> None:
        roots = choose_roots(graph)
        successors: dict[str, list[str]] = {VIRTUAL_ROOT: roots}
        for name in graph:
            successors[name] = sorted(graph.dependencies(name))
        order = reverse_postorder(successors, VIRTUAL_ROOT)
        self._idom = immediate_dominators(successors, order)
        self._children = _dominator_children(self._idom)
        self._footprints = _accumulate_sizes(graph, order, self._idom)

    def of(self, name: str) -> Footprint:
        """Return the footprint of an installed package (KeyError if unknown)."""
        return self._footprints[name]

    def all(self) -> Mapping[str, Footprint]:
        """Footprints of all packages, keyed by name."""
        return self._footprints

    def exclusive_members(self, name: str) -> list[str]:
        """Return *name* plus every package that would be freed with it, sorted."""
        members: list[str] = []
        stack = [name]
        while stack:
            current = stack.pop()
            members.append(current)
            stack.extend(self._children.get(current, ()))
        return sorted(members)


def choose_roots(graph: PackageGraph) -> list[str]:
    """Return root packages plus pseudo-roots covering unreachable packages.

    If a package is unreachable, so are all of its dependents, so the natural
    pseudo-roots are unreachable packages without any dependents. Pure cycles
    have no such member; for those we pick the alphabetically first package.
    """
    roots = graph.root_packages()
    reached = graph.reachable_from(roots)
    unreached = set(graph) - reached
    while unreached:
        tops = sorted(name for name in unreached if not graph.dependents(name))
        new_roots = tops or [min(unreached)]
        roots.extend(new_roots)
        unreached -= graph.reachable_from(new_roots, excluded=frozenset(reached))
        reached = set(graph) - unreached
    return roots


def reverse_postorder(successors: Mapping[str, Sequence[str]], start: str) -> list[str]:
    """Iterative DFS returning nodes in reverse postorder (no recursion limit)."""
    visited = {start}
    postorder: list[str] = []
    stack = [(start, iter(successors[start]))]
    while stack:
        node, children = stack[-1]
        for child in children:
            if child not in visited:
                visited.add(child)
                stack.append((child, iter(successors[child])))
                break
        else:
            stack.pop()
            postorder.append(node)
    postorder.reverse()
    return postorder


def immediate_dominators(
    successors: Mapping[str, Sequence[str]], order: Sequence[str]
) -> dict[str, str]:
    """Cooper-Harvey-Kennedy iterative dominator algorithm.

    See "A Simple, Fast Dominance Algorithm" (2001). ``order`` must be a
    reverse postorder starting at the root; the root is its own dominator.
    """
    index = {node: position for position, node in enumerate(order)}
    predecessors: dict[str, list[str]] = {node: [] for node in order}
    for node in order:
        for child in successors[node]:
            predecessors[child].append(node)

    idom = {order[0]: order[0]}
    changed = True
    while changed:
        changed = False
        for node in order[1:]:
            # The DFS parent precedes node in RPO, so at least one is processed.
            processed = [pred for pred in predecessors[node] if pred in idom]
            new_idom = processed[0]
            for pred in processed[1:]:
                new_idom = _intersect(pred, new_idom, idom, index)
            if idom.get(node) != new_idom:
                idom[node] = new_idom
                changed = True
    return idom


def _intersect(first: str, second: str, idom: Mapping[str, str], index: Mapping[str, int]) -> str:
    """Walk both nodes up the dominator tree until they meet."""
    while first != second:
        while index[first] > index[second]:
            first = idom[first]
        while index[second] > index[first]:
            second = idom[second]
    return first


def _dominator_children(idom: Mapping[str, str]) -> dict[str, list[str]]:
    children: dict[str, list[str]] = {}
    for node, parent in idom.items():
        if node != parent:
            children.setdefault(parent, []).append(node)
    return children


def _accumulate_sizes(
    graph: PackageGraph, order: Sequence[str], idom: Mapping[str, str]
) -> dict[str, Footprint]:
    """Sum subtree sizes bottom-up.

    A node's dominator always precedes it in reverse postorder, so walking the
    order backwards finishes every subtree before its parent is added upward.
    """
    packages = [name for name in order if name != VIRTUAL_ROOT]
    direct = {name: graph.package(name).installed_size for name in packages}
    total_size = dict(direct)
    total_count = dict.fromkeys(packages, 1)
    for name in reversed(packages):
        parent = idom[name]
        if parent != VIRTUAL_ROOT:
            total_size[parent] += total_size[name]
            total_count[parent] += total_count[name]
    return {name: Footprint(direct[name], total_size[name], total_count[name]) for name in packages}
