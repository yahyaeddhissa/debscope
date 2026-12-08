"""Places a treemap model on canvas coordinates and answers hit tests."""

from dataclasses import dataclass

from debscope.core.squarify import Rect, squarify
from debscope.core.treemap_model import SectionGroup, TreemapTile

HEADER_HEIGHT = 20.0
MIN_HEADER_WIDTH = 60.0


@dataclass(frozen=True, slots=True)
class TilePlacement:
    tile: TreemapTile
    rect: Rect


@dataclass(frozen=True, slots=True)
class SectionPlacement:
    group: SectionGroup
    rect: Rect
    header: Rect | None  # omitted when the section is too small to label
    tiles: tuple[TilePlacement, ...]


def layout_groups(
    groups: tuple[SectionGroup, ...], bounds: Rect, header_height: float = HEADER_HEIGHT
) -> list[SectionPlacement]:
    """Lay out sections largest first, then the blocks inside each section."""
    section_rects = squarify([float(group.size) for group in groups], bounds)
    return [
        _place_section(group, rect, header_height)
        for group, rect in zip(groups, section_rects, strict=True)
    ]


def _place_section(group: SectionGroup, rect: Rect, header_height: float) -> SectionPlacement:
    has_header = rect.height >= 2 * header_height and rect.width >= MIN_HEADER_WIDTH
    if has_header:
        header: Rect | None = Rect(rect.x, rect.y, rect.width, header_height)
        body = Rect(rect.x, rect.y + header_height, rect.width, rect.height - header_height)
    else:
        header = None
        body = rect
    tile_rects = squarify([float(tile.size) for tile in group.tiles], body)
    tiles = tuple(
        TilePlacement(tile, tile_rect)
        for tile, tile_rect in zip(group.tiles, tile_rects, strict=True)
    )
    return SectionPlacement(group, rect, header, tiles)


def find_section(placements: list[SectionPlacement], x: float, y: float) -> SectionPlacement | None:
    for placement in placements:
        if placement.rect.contains(x, y):
            return placement
    return None


def find_tile(placements: list[SectionPlacement], x: float, y: float) -> TilePlacement | None:
    for section in placements:
        for tile in section.tiles:
            if tile.rect.area > 0 and tile.rect.contains(x, y):
                return tile
    return None
