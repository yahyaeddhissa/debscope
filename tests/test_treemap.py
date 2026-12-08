import pytest

from debscope.core.graph import PackageGraph
from debscope.core.snapshot import SystemSnapshot
from debscope.core.squarify import Rect
from debscope.core.treemap_layout import find_tile, layout_groups
from debscope.core.treemap_model import (
    Metric,
    build_treemap,
    zoom_section,
)

from .conftest import make_package, sample_packages


def test_direct_metric_uses_installed_sizes(graph: PackageGraph) -> None:
    model = build_treemap(SystemSnapshot.from_graph(graph), Metric.DIRECT, min_share=0.0)

    tiles = {tile.name: tile.size for group in model.groups for tile in group.tiles}

    assert tiles["firefox"] == 100
    assert sum(tiles.values()) == sum(package.installed_size for package in graph.packages())


def test_true_footprint_metric_uses_exclusive_sizes(graph: PackageGraph) -> None:
    model = build_treemap(SystemSnapshot.from_graph(graph), Metric.TRUE_FOOTPRINT, min_share=0.0)

    tiles = {tile.name: tile.size for group in model.groups for tile in group.tiles}

    assert tiles["firefox"] == 110


def test_small_packages_merge_into_one_block(graph: PackageGraph) -> None:
    model = build_treemap(SystemSnapshot.from_graph(graph), Metric.DIRECT, min_share=0.01)

    merged = [tile for group in model.groups for tile in group.tiles if tile.merged]

    assert len(merged) == 1
    assert merged[0].members == ("ctags", "cycle-a", "cycle-b", "mail-client")
    assert merged[0].size == 7


def test_single_small_package_is_not_merged() -> None:
    packages = {
        "big": make_package("big", 1000, manual=True),
        "tiny": make_package("tiny", 1),
    }
    snapshot = SystemSnapshot.from_graph(PackageGraph(packages))

    model = build_treemap(snapshot, Metric.DIRECT, min_share=0.01)

    tiles = model.groups[0].tiles
    assert [(tile.name, tile.merged) for tile in tiles] == [("big", False), ("tiny", False)]


def test_zoom_shows_every_package_unmerged(graph: PackageGraph) -> None:
    snapshot = SystemSnapshot.from_graph(graph)

    group = zoom_section(snapshot, Metric.DIRECT, "libs")

    assert len(group.tiles) == len(sample_packages())
    assert not any(tile.merged for tile in group.tiles)


def test_layout_covers_bounds_and_finds_tiles(graph: PackageGraph) -> None:
    model = build_treemap(SystemSnapshot.from_graph(graph), Metric.DIRECT, min_share=0.0)
    bounds = Rect(0.0, 0.0, 500.0, 400.0)

    placements = layout_groups(model.groups, bounds)

    assert sum(section.rect.area for section in placements) == pytest.approx(bounds.area)
    firefox_block = next(
        tile for section in placements for tile in section.tiles if tile.tile.name == "firefox"
    )
    centre_x = firefox_block.rect.x + firefox_block.rect.width / 2
    centre_y = firefox_block.rect.y + firefox_block.rect.height / 2
    hit = find_tile(placements, centre_x, centre_y)
    assert hit is not None
    assert hit.tile.name == "firefox"


def test_sections_too_small_for_a_header_get_none() -> None:
    model = build_treemap(
        SystemSnapshot.from_graph(PackageGraph({"a": make_package("a", 5)})), Metric.DIRECT
    )

    placements = layout_groups(model.groups, Rect(0.0, 0.0, 40.0, 10.0))

    assert placements[0].header is None
