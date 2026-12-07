from debscope.core.graph import PackageGraph
from debscope.core.models import ResidualPackage
from debscope.core.package_filter import (
    AuditFilter,
    audit_counts,
    audit_members,
    origin_text,
    package_matches,
    residual_matches,
    search_terms,
)
from debscope.core.snapshot import SystemSnapshot

RESIDUAL = ResidualPackage("old-daemon", ("/etc/old-daemon.conf",), 120, False)


def test_audit_members(graph: PackageGraph) -> None:
    snapshot = SystemSnapshot.from_graph(graph)

    assert audit_members(snapshot, AuditFilter.ALL) is None
    assert audit_members(snapshot, AuditFilter.ORPHANS) == frozenset({"libold"})
    assert audit_members(snapshot, AuditFilter.THIRD_PARTY) == frozenset({"local-tool", "ppa-app"})
    assert audit_members(snapshot, AuditFilter.RESIDUAL) == frozenset()


def test_audit_counts(graph: PackageGraph) -> None:
    snapshot = SystemSnapshot.from_graph(graph, [RESIDUAL])

    counts = audit_counts(snapshot)

    assert counts[AuditFilter.ALL] == len(graph)
    assert counts[AuditFilter.MANUAL] == 6
    assert counts[AuditFilter.RESIDUAL] == 1


def test_every_term_must_match_some_field(graph: PackageGraph) -> None:
    firefox = graph.package("firefox")

    assert package_matches(firefox, search_terms("FIRE summary"))
    assert package_matches(firefox, search_terms("libs debian"))
    assert not package_matches(firefox, search_terms("fire gimp"))
    assert package_matches(firefox, search_terms("   "))


def test_local_packages_match_their_origin_text(graph: PackageGraph) -> None:
    local_tool = graph.package("local-tool")

    assert origin_text(local_tool) == "Local / Obsolete"
    assert package_matches(local_tool, search_terms("obsolete"))


def test_residual_matches_name_only() -> None:
    assert residual_matches(RESIDUAL, search_terms("daemon"))
    assert not residual_matches(RESIDUAL, search_terms("etc"))
