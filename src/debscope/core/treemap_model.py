"""Two-level treemap model: sections as groups, packages as blocks inside them."""

from collections import defaultdict
from dataclasses import dataclass
from enum import Enum

from debscope.core.snapshot import SystemSnapshot

# Blocks below this share of the total are merged, so tiny packages don't clutter.
MIN_TILE_SHARE = 0.005


class Metric(Enum):
    """What a block's area represents."""

    DIRECT = "direct"  # the package's own installed size
    TRUE_FOOTPRINT = "true-footprint"  # space freed by removing it, dependencies included


@dataclass(frozen=True, slots=True)
class TreemapTile:
    """One block: a package, or the merged remainder of a section when *merged*."""

    name: str  # package name; empty for a merged block
    size: int  # bytes for the chosen metric
    members: tuple[str, ...]  # one package, or every package folded into a merged block
    merged: bool


@dataclass(frozen=True, slots=True)
class SectionGroup:
    """All blocks of one Debian section, largest first."""

    section: str
    size: int
    tiles: tuple[TreemapTile, ...]


@dataclass(frozen=True, slots=True)
class TreemapModel:
    """Section groups for one metric, largest section first."""

    metric: Metric
    groups: tuple[SectionGroup, ...]


def metric_size(snapshot: SystemSnapshot, name: str, metric: Metric) -> int:
    """Bytes a package contributes under *metric*."""
    footprint = snapshot.footprints.of(name)
    if metric is Metric.DIRECT:
        return footprint.direct_size
    return footprint.exclusive_size


def build_treemap(
    snapshot: SystemSnapshot, metric: Metric, min_share: float = MIN_TILE_SHARE
) -> TreemapModel:
    """Group every sized package by section, merging blocks below *min_share*."""
    sizes = {
        package.name: metric_size(snapshot, package.name, metric)
        for package in snapshot.graph.packages()
    }
    threshold = sum(sizes.values()) * min_share
    entries: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for package in snapshot.graph.packages():
        if sizes[package.name] > 0:
            entries[package.section].append((package.name, sizes[package.name]))
    groups = [_section_group(section, items, threshold) for section, items in entries.items()]
    groups.sort(key=lambda group: (-group.size, group.section))
    return TreemapModel(metric, tuple(groups))


def zoom_section(snapshot: SystemSnapshot, metric: Metric, section: str) -> SectionGroup:
    """Every package of *section* as its own block, with nothing merged."""
    items = [
        (package.name, metric_size(snapshot, package.name, metric))
        for package in snapshot.graph.packages()
        if package.section == section
    ]
    return _section_group(section, [item for item in items if item[1] > 0], 0.0)


def _section_group(section: str, items: list[tuple[str, int]], threshold: float) -> SectionGroup:
    tiles = [
        TreemapTile(name, size, (name,), merged=False) for name, size in items if size >= threshold
    ]
    small = sorted((name, size) for name, size in items if size < threshold)
    if len(small) == 1:
        name, size = small[0]
        tiles.append(TreemapTile(name, size, (name,), merged=False))
    elif small:
        names = tuple(name for name, _ in small)
        tiles.append(TreemapTile("", sum(size for _, size in small), names, merged=True))
    tiles.sort(key=lambda tile: (-tile.size, tile.name))
    return SectionGroup(section, sum(tile.size for tile in tiles), tuple(tiles))
