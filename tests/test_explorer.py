from debscope.core.explorer import MAX_DEPENDENCY_NODES, NodeRole, build_explorer
from debscope.core.graph import PackageGraph
from debscope.core.models import DependencyChain, DepKind
from debscope.core.why import why_installed

from .conftest import make_package


def test_why_chain_nodes_lead_into_the_target(graph: PackageGraph) -> None:
    chains = why_installed(graph, "libbabl")

    layout = build_explorer(graph, "libbabl", chains)

    upstream = [node for node in layout.nodes if node.role is NodeRole.UPSTREAM]
    target = next(node for node in layout.nodes if node.role is NodeRole.TARGET)
    assert [node.name for node in upstream] == ["gimp", "libgegl"]
    assert all(node.x < target.x for node in upstream)
    assert [(link.source.name, link.target.name) for link in layout.links] == [
        ("gimp", "libgegl"),
        ("libgegl", "libbabl"),
    ]


def test_manual_package_lists_its_dependencies(graph: PackageGraph) -> None:
    chains = [DependencyChain(("firefox",), ())]

    layout = build_explorer(graph, "firefox", chains)

    downstream = [node.name for node in layout.nodes if node.role is NodeRole.DOWNSTREAM]
    assert downstream == ["libgtk3", "libnss3"]
    assert not any(node.role is NodeRole.UPSTREAM for node in layout.nodes)
    assert layout.hidden_dependencies == 0


def test_weak_links_keep_their_kind(graph: PackageGraph) -> None:
    chains = why_installed(graph, "gimp-data")

    layout = build_explorer(graph, "gimp-data", chains)

    assert [link.kind for link in layout.links] == [DepKind.RECOMMENDS]


def test_dependencies_are_capped() -> None:
    packages = {
        "hub": make_package("hub", 1, manual=True, depends=[f"dep{n}" for n in range(60)]),
    }
    for number in range(60):
        packages[f"dep{number}"] = make_package(f"dep{number}", 1)
    graph = PackageGraph(packages)

    layout = build_explorer(graph, "hub", [DependencyChain(("hub",), ())])

    assert len([node for node in layout.nodes if node.role is NodeRole.DOWNSTREAM]) == (
        MAX_DEPENDENCY_NODES
    )
    assert layout.hidden_dependencies == 60 - MAX_DEPENDENCY_NODES
