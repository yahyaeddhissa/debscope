"""Treemap view: metric toggle, zoom into a section, and the block map."""

from typing import Any, ClassVar

from gi.repository import Adw, GObject, Gtk

from debscope.core.snapshot import SystemSnapshot
from debscope.core.treemap_model import Metric, SectionGroup, build_treemap, zoom_section
from debscope.i18n import _
from debscope.ui.treemap_canvas import TreemapCanvas

METRIC_LABELS: dict[Metric, str] = {
    Metric.DIRECT: _("Direct Size"),
    Metric.TRUE_FOOTPRINT: _("True Footprint"),
}


class TreemapPage(Gtk.Box):
    """Emits ``package-selected`` when a block is clicked."""

    __gsignals__: ClassVar[dict[str, Any]] = {
        "package-selected": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
    }

    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self._snapshot: SystemSnapshot | None = None
        self._metric = Metric.DIRECT
        self._zoomed: str | None = None
        self._canvas = TreemapCanvas()
        self._canvas.connect("package-selected", self._on_package_selected)
        self._canvas.connect("zoom-requested", lambda _canvas, section: self._zoom(section))
        self.append(self._build_toolbar())
        self.append(self._canvas)

    def set_snapshot(self, snapshot: SystemSnapshot) -> None:
        self._snapshot = snapshot
        self._zoomed = None
        self._rebuild()

    def set_selected(self, name: str | None) -> None:
        self._canvas.set_selected(name)

    def _build_toolbar(self) -> Gtk.Box:
        bar = Gtk.Box(spacing=12, margin_top=6, margin_bottom=6, margin_start=12, margin_end=12)
        self._metric_toggle = Adw.ToggleGroup()
        for metric, label in METRIC_LABELS.items():
            text = Gtk.Label(label=label, margin_start=6, margin_end=6)
            self._metric_toggle.add(Adw.Toggle(name=metric.value, child=text))
        self._metric_toggle.set_active_name(self._metric.value)
        self._metric_toggle.connect("notify::active-name", self._on_metric_changed)
        self._back = Gtk.Button(label=_("All Sections"), icon_name="go-previous-symbolic")
        self._back.connect("clicked", lambda _button: self._zoom(None))
        self._section_label = Gtk.Label(xalign=0.0, hexpand=True, css_classes=["dim-label"])
        bar.append(self._metric_toggle)
        bar.append(self._back)
        bar.append(self._section_label)
        return bar

    def _on_metric_changed(self, toggle: Adw.ToggleGroup, _param: Any) -> None:
        self._metric = Metric(toggle.get_active_name())
        self._rebuild()

    def _on_package_selected(self, _canvas: TreemapCanvas, name: str) -> None:
        self.emit("package-selected", name)

    def _zoom(self, section: str | None) -> None:
        self._zoomed = section
        self._rebuild()

    def _rebuild(self) -> None:
        if self._snapshot is None:
            return
        groups = self._groups()
        self._canvas.set_model(groups, METRIC_LABELS[self._metric])
        self._back.set_visible(self._zoomed is not None)
        self._section_label.set_text(self._zoomed or "")

    def _groups(self) -> tuple[SectionGroup, ...]:
        assert self._snapshot is not None
        if self._zoomed is not None:
            return (zoom_section(self._snapshot, self._metric, self._zoomed),)
        return build_treemap(self._snapshot, self._metric).groups
