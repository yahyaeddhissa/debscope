from debscope.core.graph import PackageGraph
from debscope.core.models import DependencyChain, DepKind
from debscope.core.why import why_installed


def test_single_chain_to_manual_root(graph: PackageGraph) -> None:
    chains = why_installed(graph, "libbabl")

    assert chains == [
        DependencyChain(("gimp", "libgegl", "libbabl"), (DepKind.DEPENDS, DepKind.DEPENDS))
    ]


def test_chains_come_shortest_first_one_per_root(graph: PackageGraph) -> None:
    chains = why_installed(graph, "libglib")

    assert [chain.packages for chain in chains] == [
        ("ppa-app", "libglib"),
        ("firefox", "libgtk3", "libglib"),
        ("gimp", "libgtk3", "libglib"),
    ]


def test_max_chains_limits_results(graph: PackageGraph) -> None:
    chains = why_installed(graph, "libglib", max_chains=1)

    assert [chain.root for chain in chains] == ["ppa-app"]


def test_weak_edges_are_reported(graph: PackageGraph) -> None:
    chains = why_installed(graph, "gimp-data")

    assert chains[0].kinds == (DepKind.RECOMMENDS,)


def test_manual_package_explains_itself(graph: PackageGraph) -> None:
    assert why_installed(graph, "firefox") == [DependencyChain(("firefox",), ())]


def test_orphan_has_no_chains(graph: PackageGraph) -> None:
    assert why_installed(graph, "libolddep") == []


def test_essential_packages_are_roots(essential_graph: PackageGraph) -> None:
    assert why_installed(essential_graph, "bash") == [DependencyChain(("bash",), ())]
    assert [chain.packages for chain in why_installed(essential_graph, "libc")] == [
        ("app", "libc"),
        ("bash", "libc"),
    ]
