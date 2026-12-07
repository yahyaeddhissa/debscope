"""One consistent, immutable view of the system's package state."""

from collections.abc import Callable
from dataclasses import dataclass, field

from debscope.core import audits
from debscope.core.cascade import compute_cascade
from debscope.core.footprint import FootprintIndex
from debscope.core.graph import DEFAULT_KEEP_KINDS, PackageGraph
from debscope.core.models import CascadeFootprint, DependencyChain, DepKind, ResidualPackage
from debscope.core.origins import OriginPolicy, load_origin_policy
from debscope.core.residual import query_residual_packages
from debscope.core.why import DEFAULT_MAX_CHAINS, why_installed
from debscope.i18n import _


@dataclass(slots=True)
class SystemSnapshot:
    """Graph, footprints and audit results computed from a single cache load."""

    graph: PackageGraph
    footprints: FootprintIndex
    residuals: list[ResidualPackage]
    _cascades: dict[tuple[str, ...], CascadeFootprint] = field(default_factory=dict)

    @classmethod
    def from_graph(
        cls, graph: PackageGraph, residuals: list[ResidualPackage] | None = None
    ) -> "SystemSnapshot":
        """Build a snapshot from an existing graph (used by tests and the loader)."""
        return cls(graph, FootprintIndex(graph), residuals or [])

    def why(self, name: str, max_chains: int = DEFAULT_MAX_CHAINS) -> list[DependencyChain]:
        """Shortest chains from manual packages to *name*."""
        return why_installed(self.graph, name, max_chains)

    def cascade(self, *names: str) -> CascadeFootprint:
        """Cascade footprint of removing *names* together, cached per name set."""
        key = tuple(sorted(names))
        if key not in self._cascades:
            self._cascades[key] = compute_cascade(self.graph, key)
        return self._cascades[key]

    def orphans(self) -> list[str]:
        """See `audits.find_orphans`."""
        return audits.find_orphans(self.graph)

    def manual(self) -> list[str]:
        """See `audits.find_manual`."""
        return audits.find_manual(self.graph)

    def third_party(self) -> list[str]:
        """See `audits.find_third_party`."""
        return audits.find_third_party(self.graph)


def build_snapshot(
    policy: OriginPolicy | None = None,
    keep_kinds: frozenset[DepKind] = DEFAULT_KEEP_KINDS,
    progress: Callable[[str], None] | None = None,
) -> SystemSnapshot:
    """Load everything from APT and dpkg. Blocking: call from a worker thread."""
    # Imported here so the rest of core (and the tests) work without python3-apt.
    from debscope.core.apt_loader import load_installed_packages

    report = progress or (lambda _message: None)
    packages = load_installed_packages(policy or load_origin_policy(), report)
    report(_("Computing dependency graph"))
    graph = PackageGraph(packages, keep_kinds)
    report(_("Scanning residual configuration files"))
    residuals = query_residual_packages()
    return SystemSnapshot.from_graph(graph, residuals)
