from debscope.core.footprint import FootprintIndex
from debscope.core.graph import PackageGraph
from debscope.core.models import DepKind

from .conftest import make_package, sample_packages


def test_exclusive_footprint_includes_only_unshared_dependencies(graph: PackageGraph) -> None:
    index = FootprintIndex(graph)

    assert index.exclusive_members("firefox") == ["firefox", "libnss3"]
    assert index.of("firefox").exclusive_size == 110
    assert index.of("firefox").direct_size == 100
    assert index.exclusive_members("gimp") == ["gimp", "gimp-data", "libbabl", "libgegl"]
    assert index.of("gimp").exclusive_size == 105


def test_shared_library_footprint_excludes_what_others_still_need(graph: PackageGraph) -> None:
    index = FootprintIndex(graph)

    # libglib is also needed directly by ppa-app, so removing libgtk3 cannot free it.
    assert index.exclusive_members("libgtk3") == ["libcairo", "libgtk3"]
    assert index.of("libgtk3").exclusive_size == 46


def test_installed_alternatives_keep_each_other(graph: PackageGraph) -> None:
    index = FootprintIndex(graph)

    assert index.exclusive_members("exim") == ["exim"]
    assert index.exclusive_members("mail-client") == ["exim", "mail-client", "postfix"]


def test_suggests_are_kept_by_default(graph: PackageGraph) -> None:
    index = FootprintIndex(graph)

    assert index.exclusive_members("vim") == ["ctags", "vim", "vim-runtime"]


def test_orphan_subtree_and_cycles_get_footprints(graph: PackageGraph) -> None:
    index = FootprintIndex(graph)

    assert index.exclusive_members("libold") == ["libold", "libolddep"]
    assert index.of("libold").exclusive_size == 25
    assert index.of("cycle-a").exclusive_count == 2
    assert index.of("cycle-b").exclusive_count == 1


def test_every_package_has_a_footprint(graph: PackageGraph) -> None:
    index = FootprintIndex(graph)

    assert set(index.all()) == set(graph)


def test_essential_roots_keep_shared_dependencies(essential_graph: PackageGraph) -> None:
    index = FootprintIndex(essential_graph)

    # bash keeps libc installed, so removing app frees only app itself.
    assert index.exclusive_members("app") == ["app"]
    assert index.exclusive_members("bash") == ["bash", "libtinfo"]


def test_depends_only_graph_shrinks_footprints() -> None:
    graph = PackageGraph(sample_packages(), keep_kinds=frozenset({DepKind.DEPENDS}))
    index = FootprintIndex(graph)

    assert index.exclusive_members("gimp") == ["gimp", "libbabl", "libgegl"]
    assert index.exclusive_members("gimp-data") == ["gimp-data"]


def test_deep_chain_does_not_hit_recursion_limit() -> None:
    depth = 5000
    packages = {"root": make_package("root", 1, manual=True, depends=["node0"])}
    for position in range(depth):
        following = [f"node{position + 1}"] if position + 1 < depth else []
        packages[f"node{position}"] = make_package(f"node{position}", 1, depends=following)

    index = FootprintIndex(PackageGraph(packages))

    assert index.of("root").exclusive_size == depth + 1
