"""Cairo drawing of a laid-out treemap: section headers, blocks and labels."""

import zlib

import cairo

from debscope.core.squarify import Rect
from debscope.core.treemap_layout import SectionPlacement, TilePlacement
from debscope.core.treemap_model import TreemapTile
from debscope.core.units import format_size
from debscope.i18n import ngettext
from debscope.ui.cairo_text import RGB, draw_text, hex_to_rgb

# Fixed hues that read well on both light and dark backgrounds.
SECTION_PALETTE = (
    "#3584e4",
    "#26a269",
    "#c64600",
    "#9141ac",
    "#2190a4",
    "#c01c28",
    "#865e3c",
    "#b5835a",
    "#e5a50a",
    "#613583",
)
BACKGROUND: RGB = (0.13, 0.13, 0.13)
WHITE: RGB = (1.0, 1.0, 1.0)
SOFT_WHITE: RGB = (0.92, 0.92, 0.92)
GAP = 1.0
SELECTED_OUTLINE = 2.5


def section_color(section: str) -> RGB:
    """A colour that depends only on the section name, so zooming keeps it."""
    index = zlib.crc32(section.encode()) % len(SECTION_PALETTE)
    return hex_to_rgb(SECTION_PALETTE[index])


def draw_treemap(
    cr: cairo.Context,
    placements: list[SectionPlacement],
    selected: str | None,
) -> None:
    for section in placements:
        color = section_color(section.group.section)
        if section.header is not None:
            _fill(cr, section.header, _darken(color))
            draw_text(
                cr,
                section.group.section,
                section.header.x + 6,
                section.header.y + 3,
                section.header.width - 12,
                WHITE,
                size=9.0,
                bold=True,
            )
        for placement in section.tiles:
            _draw_tile(cr, placement, color, selected)


def _draw_tile(
    cr: cairo.Context, placement: TilePlacement, color: RGB, selected: str | None
) -> None:
    rect = placement.rect.inset(GAP)
    if rect.width <= 0 or rect.height <= 0:
        return
    _fill(cr, rect, color)
    if selected is not None and placement.tile.name == selected:
        _outline(cr, rect)
    _draw_label(cr, placement.tile, rect)


def _draw_label(cr: cairo.Context, tile: TreemapTile, rect: Rect) -> None:
    if rect.width < 36 or rect.height < 16:
        return
    used = draw_text(cr, _title(tile), rect.x + 4, rect.y + 3, rect.width - 8, WHITE)
    if rect.height >= 40 and rect.width >= 70:
        draw_text(
            cr,
            format_size(tile.size),
            rect.x + 4,
            rect.y + 3 + used + 1,
            rect.width - 8,
            SOFT_WHITE,
            size=8.0,
        )


def _title(tile: TreemapTile) -> str:
    if tile.merged:
        count = len(tile.members)
        return ngettext("{count} small package", "{count} small packages", count).format(
            count=count
        )
    return tile.name


def _fill(cr: cairo.Context, rect: Rect, color: RGB) -> None:
    cr.set_source_rgb(*color)
    cr.rectangle(rect.x, rect.y, rect.width, rect.height)
    cr.fill()


def _outline(cr: cairo.Context, rect: Rect) -> None:
    half = SELECTED_OUTLINE / 2
    cr.set_source_rgb(*WHITE)
    cr.set_line_width(SELECTED_OUTLINE)
    cr.rectangle(
        rect.x + half,
        rect.y + half,
        rect.width - SELECTED_OUTLINE,
        rect.height - SELECTED_OUTLINE,
    )
    cr.stroke()


def _darken(color: RGB, factor: float = 0.7) -> RGB:
    red, green, blue = color
    return (red * factor, green * factor, blue * factor)
