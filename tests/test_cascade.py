from debscope.core.cascade import compute_cascade
from debscope.core.graph import PackageGraph
from debscope.core.snapshot import SystemSnapshot


def test_removing_shared_library_breaks_dependents_and_orphans_their_deps(
    graph: PackageGraph,
) -> None:
    cascade = compute_cascade(graph, ["libgtk3"])

    assert cascade.removed == ("firefox", "gimp", "libgtk3")
    assert cascade.orphaned == ("gimp-data", "libbabl", "libcairo", "libgegl", "libnss3")
    assert cascade.total_size == 40 + 100 + 50 + 10 + 20 + 5 + 30 + 6


def test_remaining_alternative_prevents_breakage(graph: PackageGraph) -> None:
    cascade = compute_cascade(graph, ["exim"])

    assert cascade.removed == ("exim",)
    assert cascade.orphaned == ()
    assert cascade.total_size == 4


def test_removing_all_alternatives_breaks_dependent(graph: PackageGraph) -> None:
    cascade = compute_cascade(graph, ["exim", "postfix"])

    assert cascade.removed == ("exim", "mail-client", "postfix")


def test_existing_orphans_are_not_credited(graph: PackageGraph) -> None:
    cascade = compute_cascade(graph, ["vim"])

    assert "libold" not in cascade.orphaned
    assert cascade.orphaned == ("ctags", "vim-runtime")


def test_essential_packages_keep_dependencies_after_removal(
    essential_graph: PackageGraph,
) -> None:
    cascade = compute_cascade(essential_graph, ["app"])

    assert cascade.removed == ("app",)
    assert cascade.orphaned == ()


def test_snapshot_caches_cascades_per_name_set(graph: PackageGraph) -> None:
    snapshot = SystemSnapshot.from_graph(graph)

    assert snapshot.cascade("exim", "postfix") is snapshot.cascade("postfix", "exim")
