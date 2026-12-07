"""Directed dependency graph over installed packages."""

from collections.abc import Iterable, Iterator, Mapping

from debscope.core.models import DepKind, PackageInfo

# Matches APT's autoremove defaults (Recommends and Suggests are "important").
DEFAULT_KEEP_KINDS: frozenset[DepKind] = frozenset(DepKind)


class PackageGraph:
    """Edges point from a package to the installed packages it keeps installed.

    Only edges whose kind is in ``keep_kinds`` are stored. When a package
    reaches the same dependency through several kinds, the strongest wins.
    """

    def __init__(
        self,
        packages: Mapping[str, PackageInfo],
        keep_kinds: frozenset[DepKind] = DEFAULT_KEEP_KINDS,
    ) -> None:
        self.keep_kinds = keep_kinds
        self._packages = dict(packages)
        self._forward: dict[str, dict[str, DepKind]] = {name: {} for name in self._packages}
        self._reverse: dict[str, dict[str, DepKind]] = {name: {} for name in self._packages}
        for package in self._packages.values():
            self._add_edges(package)

    def _add_edges(self, package: PackageInfo) -> None:
        candidates: list[tuple[str, DepKind]] = []
        candidates += [(name, DepKind.DEPENDS) for name in package.hard_depends]
        candidates += [(name, DepKind.RECOMMENDS) for name in package.recommends]
        candidates += [(name, DepKind.SUGGESTS) for name in package.suggests]
        for target, kind in candidates:
            if kind not in self.keep_kinds or target == package.name:
                continue
            if target in self._packages:
                self._link(package.name, target, kind)

    def _link(self, source: str, target: str, kind: DepKind) -> None:
        existing = self._forward[source].get(target)
        if existing is None or kind.value < existing.value:
            self._forward[source][target] = kind
            self._reverse[target][source] = kind

    def __contains__(self, name: object) -> bool:
        return name in self._packages

    def __len__(self) -> int:
        return len(self._packages)

    def __iter__(self) -> Iterator[str]:
        return iter(self._packages)

    def package(self, name: str) -> PackageInfo:
        """Return the metadata of an installed package (KeyError if unknown)."""
        return self._packages[name]

    def packages(self) -> Iterable[PackageInfo]:
        """Iterate over all installed packages."""
        return self._packages.values()

    def dependencies(self, name: str) -> Mapping[str, DepKind]:
        """Installed packages that *name* keeps installed."""
        return self._forward[name]

    def dependents(self, name: str) -> Mapping[str, DepKind]:
        """Installed packages that keep *name* installed."""
        return self._reverse[name]

    def manual_packages(self) -> list[str]:
        """Names of all manually installed packages, sorted."""
        return sorted(p.name for p in self._packages.values() if p.is_manual)

    def root_packages(self) -> list[str]:
        """Names of packages APT never autoremoves (manual, Essential or Protected)."""
        return sorted(p.name for p in self._packages.values() if p.is_root)

    def reachable_from(
        self, starts: Iterable[str], excluded: frozenset[str] = frozenset()
    ) -> set[str]:
        """Return every package reachable from *starts*, never entering *excluded*."""
        seen: set[str] = set()
        stack = [name for name in starts if name not in excluded]
        while stack:
            name = stack.pop()
            if name in seen:
                continue
            seen.add(name)
            stack.extend(dep for dep in self._forward[name] if dep not in excluded)
        return seen
