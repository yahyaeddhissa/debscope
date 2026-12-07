from debscope.core.audits import find_local, find_manual, find_orphans, find_third_party
from debscope.core.graph import PackageGraph
from debscope.core.models import DepKind

from .conftest import sample_packages


def test_orphans_have_no_installed_dependents(graph: PackageGraph) -> None:
    # cycle-a/cycle-b depend on each other, so neither is an orphan by definition.
    assert find_orphans(graph) == ["libold"]


def test_auto_installed_root_packages_are_not_orphans(
    essential_graph: PackageGraph,
) -> None:
    assert find_orphans(essential_graph) == ["stale"]


def test_weak_dependents_count_only_when_kept() -> None:
    graph = PackageGraph(sample_packages(), keep_kinds=frozenset({DepKind.DEPENDS}))

    assert find_orphans(graph) == ["ctags", "gimp-data", "libold"]


def test_third_party_includes_local_packages(graph: PackageGraph) -> None:
    assert find_third_party(graph) == ["local-tool", "ppa-app"]
    assert find_local(graph) == ["local-tool"]


def test_manual_packages(graph: PackageGraph) -> None:
    assert find_manual(graph) == [
        "firefox",
        "gimp",
        "local-tool",
        "mail-client",
        "ppa-app",
        "vim",
    ]
