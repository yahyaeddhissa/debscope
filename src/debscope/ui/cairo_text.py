"""Pango text and colour helpers shared by the Cairo canvases."""

import cairo
from gi.repository import Pango, PangoCairo

RGB = tuple[float, float, float]


def hex_to_rgb(hex_color: str) -> RGB:
    value = hex_color.removeprefix("#")
    red, green, blue = (int(value[index : index + 2], 16) / 255 for index in (0, 2, 4))
    return (red, green, blue)


def draw_text(
    cr: cairo.Context,
    text: str,
    x: float,
    y: float,
    max_width: float,
    color: RGB,
    size: float = 9.0,
    bold: bool = False,
) -> float:
    """Draw one ellipsized line at (x, y); returns the line height in pixels."""
    if max_width <= 0:
        return 0.0
    layout = PangoCairo.create_layout(cr)
    font = Pango.FontDescription()
    font.set_family("sans-serif")
    font.set_size(int(size * Pango.SCALE))
    if bold:
        font.set_weight(Pango.Weight.BOLD)
    layout.set_font_description(font)
    layout.set_text(text, -1)
    layout.set_width(int(max_width * Pango.SCALE))
    layout.set_ellipsize(Pango.EllipsizeMode.END)
    layout.set_single_paragraph_mode(True)
    cr.set_source_rgb(*color)
    cr.move_to(x, y)
    PangoCairo.show_layout(cr, layout)
    _, height = layout.get_pixel_size()
    return float(height)
