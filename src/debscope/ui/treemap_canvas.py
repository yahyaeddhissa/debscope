"""Interactive treemap drawing area: hover tooltips, selection and zoom."""

from typing import Any, ClassVar

from gi.repository import GObject, Gtk

from debscope.core.squarify import Rect
from debscope.core.treemap_layout import (
    SectionPlacement,
    TilePlacement,
    find_section,
    find_tile,
    layout_groups,
)
from debscope.core.treemap_model import SectionGroup
from debscope.core.units import format_size
from debscope.i18n import _
from debscope.ui.treemap_draw import BACKGROUND, draw_treemap

PADDING = 4.0
MAX_LISTED_NAMES = 8


class TreemapCanvas(Gtk.DrawingArea):
    """Emits ``package-selected`` on a click and ``zoom-requested`` on a double-click."""

    __gsignals__: ClassVar[dict[str, Any]] = {
        "package-selected": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
        "zoom-requested": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
    }

    def __init__(self) -> None:
        super().__init__(hexpand=True, vexpand=True)
        self._groups: tuple[SectionGroup, ...] = ()
        self._size_title = ""
        self._selected: str | None = None
        self._placements: list[SectionPlacement] = []
        self.set_draw_func(self._draw)
        click = Gtk.GestureClick()
        click.connect("pressed", self._on_pressed)
        self.add_controller(click)
        self.set_has_tooltip(True)
        self.connect("query-tooltip", self._on_query_tooltip)

    def set_model(self, groups: tuple[SectionGroup, ...], size_title: str) -> None:
        self._groups = groups
        self._size_title = size_title
        self.queue_draw()

    def set_selected(self, name: str | None) -> None:
        self._selected = name
        self.queue_draw()

    def _draw(self, _area: Gtk.DrawingArea, cr: Any, width: int, height: int) -> None:
        cr.set_source_rgb(*BACKGROUND)
        cr.paint()
        bounds = Rect(PADDING, PADDING, width - 2 * PADDING, height - 2 * PADDING)
        self._placements = layout_groups(self._groups, bounds)
        draw_treemap(cr, self._placements, self._selected)

    def _on_pressed(self, _gesture: Gtk.GestureClick, n_press: int, x: float, y: float) -> None:
        if n_press >= 2:
            section = find_section(self._placements, x, y)
            if section is not None:
                self.emit("zoom-requested", section.group.section)
            return
        placement = find_tile(self._placements, x, y)
        if placement is not None and not placement.tile.merged:
            self.emit("package-selected", placement.tile.name)

    def _on_query_tooltip(
        self, _widget: Gtk.Widget, x: float, y: float, _keyboard: bool, tooltip: Gtk.Tooltip
    ) -> bool:
        placement = find_tile(self._placements, x, y)
        section = find_section(self._placements, x, y)
        if placement is None or section is None:
            return False
        tooltip.set_text(self._tooltip_text(placement, section.group.section))
        return True

    def _tooltip_text(self, placement: TilePlacement, section: str) -> str:
        tile = placement.tile
        size = format_size(tile.size)
        if not tile.merged:
            return f"{tile.name}\n{_('Section')}: {section}\n{self._size_title}: {size}"
        names = list(tile.members[:MAX_LISTED_NAMES])
        if len(tile.members) > MAX_LISTED_NAMES:
            names.append("…")
        return (
            f"{_('Small packages in')} {section}: {len(tile.members)}\n"
            f"{self._size_title}: {size}\n{', '.join(names)}"
        )
