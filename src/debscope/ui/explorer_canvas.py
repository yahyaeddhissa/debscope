"""Cairo canvas for the dependency explorer: links, nodes and captions."""

from dataclasses import dataclass
from math import ceil, pi
from typing import Any, ClassVar

import cairo
from gi.repository import Adw, GObject, Gtk

from debscope.core.explorer import ExplorerLayout, Link, NodeBox, NodeRole
from debscope.core.models import DepKind
from debscope.i18n import _
from debscope.ui.cairo_text import RGB, draw_text

RADIUS = 8.0
DASH = (6.0, 4.0)
EDGE_LABEL_SIZE = 8.0
TARGET_FILL: RGB = (0.21, 0.52, 0.89)
WHITE: RGB = (1.0, 1.0, 1.0)


@dataclass(frozen=True, slots=True)
class Palette:
    background: RGB
    node_fill: RGB
    node_border: RGB
    text: RGB
    dim_text: RGB
    link: RGB


LIGHT = Palette(
    background=(0.97, 0.97, 0.97),
    node_fill=(1.0, 1.0, 1.0),
    node_border=(0.80, 0.80, 0.80),
    text=(0.12, 0.12, 0.12),
    dim_text=(0.40, 0.40, 0.40),
    link=(0.50, 0.50, 0.50),
)
DARK = Palette(
    background=(0.14, 0.14, 0.14),
    node_fill=(0.22, 0.22, 0.22),
    node_border=(0.36, 0.36, 0.36),
    text=(0.95, 0.95, 0.95),
    dim_text=(0.70, 0.70, 0.70),
    link=(0.62, 0.62, 0.62),
)


class ExplorerCanvas(Gtk.DrawingArea):
    """Emits ``navigate`` with a package name when a non-target node is clicked."""

    __gsignals__: ClassVar[dict[str, Any]] = {
        "navigate": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
    }

    def __init__(self) -> None:
        super().__init__()
        self._layout: ExplorerLayout | None = None
        self._caption = ""
        self.set_draw_func(self._draw)
        click = Gtk.GestureClick()
        click.connect("pressed", self._on_pressed)
        self.add_controller(click)
        Adw.StyleManager.get_default().connect("notify::dark", lambda *_args: self.queue_draw())

    def set_explorer(self, layout: ExplorerLayout, caption: str) -> None:
        self._layout = layout
        self._caption = caption
        self.set_content_width(ceil(layout.width))
        self.set_content_height(ceil(layout.height))
        self.queue_draw()

    def _draw(self, _area: Gtk.DrawingArea, cr: cairo.Context, _width: int, _height: int) -> None:
        if self._layout is None:
            return
        palette = DARK if Adw.StyleManager.get_default().get_dark() else LIGHT
        cr.set_source_rgb(*palette.background)
        cr.paint()
        for link in self._layout.links:
            _draw_link(cr, link, self._layout, palette)
        for node in self._layout.nodes:
            _draw_node(cr, node, self._layout, palette)
        _draw_captions(cr, self._layout, self._caption, palette)

    def _on_pressed(self, _gesture: Gtk.GestureClick, _n_press: int, x: float, y: float) -> None:
        if self._layout is None:
            return
        node = _node_at(self._layout, x, y)
        if node is not None and node.role is not NodeRole.TARGET:
            self.emit("navigate", node.name)


def _node_at(layout: ExplorerLayout, x: float, y: float) -> NodeBox | None:
    for node in layout.nodes:
        inside_x = node.x <= x < node.x + layout.node_width
        inside_y = node.y <= y < node.y + layout.node_height
        if inside_x and inside_y:
            return node
    return None


def _draw_link(cr: cairo.Context, link: Link, layout: ExplorerLayout, palette: Palette) -> None:
    start_x = link.source.x + layout.node_width
    start_y = link.source.y + layout.node_height / 2
    end_x = link.target.x
    end_y = link.target.y + layout.node_height / 2
    middle = (start_x + end_x) / 2
    cr.set_source_rgb(*palette.link)
    cr.set_line_width(1.5)
    cr.set_dash(() if link.kind is DepKind.DEPENDS else DASH)
    cr.move_to(start_x, start_y)
    cr.curve_to(middle, start_y, middle, end_y, end_x, end_y)
    cr.stroke()
    cr.set_dash(())
    label = _edge_label(link.kind)
    if label:
        draw_text(
            cr,
            label,
            middle - 40,
            (start_y + end_y) / 2 - 12,
            80,
            palette.dim_text,
            EDGE_LABEL_SIZE,
        )


def _draw_node(cr: cairo.Context, node: NodeBox, layout: ExplorerLayout, palette: Palette) -> None:
    width, height = layout.node_width, layout.node_height
    _rounded_rect(cr, node.x, node.y, width, height)
    is_target = node.role is NodeRole.TARGET
    cr.set_source_rgb(*(TARGET_FILL if is_target else palette.node_fill))
    cr.fill_preserve()
    cr.set_source_rgb(*palette.node_border)
    cr.set_line_width(1.0)
    cr.stroke()
    text_color = WHITE if is_target else palette.text
    text_y = node.y + (height - 16) / 2
    draw_text(cr, node.name, node.x + 10, text_y, width - 20, text_color, size=9.5, bold=is_target)


def _draw_captions(
    cr: cairo.Context, layout: ExplorerLayout, caption: str, palette: Palette
) -> None:
    upstream_x = min((node.x for node in layout.nodes), default=0.0)
    draw_text(cr, _("Why installed"), upstream_x, 8, 200, palette.dim_text, bold=True)
    downstream = [node for node in layout.nodes if node.role is NodeRole.DOWNSTREAM]
    if downstream:
        x = downstream[0].x
        draw_text(cr, _("Depends on"), x, 8, 200, palette.dim_text, bold=True)
        last = max(node.y for node in downstream)
        if layout.hidden_dependencies:
            note = _("…and {count} more").format(count=layout.hidden_dependencies)
            draw_text(cr, note, x, last + layout.node_height + 6, 200, palette.dim_text)
    target = next(node for node in layout.nodes if node.role is NodeRole.TARGET)
    if caption:
        draw_text(cr, caption, target.x, target.y + layout.node_height + 8, 240, palette.dim_text)


def _edge_label(kind: DepKind) -> str:
    if kind is DepKind.RECOMMENDS:
        return _("recommends")
    if kind is DepKind.SUGGESTS:
        return _("suggests")
    return ""


def _rounded_rect(cr: cairo.Context, x: float, y: float, width: float, height: float) -> None:
    cr.new_sub_path()
    cr.arc(x + width - RADIUS, y + RADIUS, RADIUS, -pi / 2, 0)
    cr.arc(x + width - RADIUS, y + height - RADIUS, RADIUS, 0, pi / 2)
    cr.arc(x + RADIUS, y + height - RADIUS, RADIUS, pi / 2, pi)
    cr.arc(x + RADIUS, y + RADIUS, RADIUS, pi, 3 * pi / 2)
    cr.close_path()
