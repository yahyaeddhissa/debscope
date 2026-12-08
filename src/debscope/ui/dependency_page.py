"""Dependency explorer page: why-chains and dependencies of the selected package."""

from typing import Any, ClassVar

from gi.repository import Adw, GObject, Gtk

from debscope.core.explorer import build_explorer
from debscope.core.models import PackageInfo
from debscope.core.snapshot import SystemSnapshot
from debscope.i18n import _
from debscope.ui.explorer_canvas import ExplorerCanvas
from debscope.ui.package_relations import root_reason


class DependencyPage(Gtk.Stack):
    """Emits ``navigate`` when a package in the explorer is clicked."""

    __gsignals__: ClassVar[dict[str, Any]] = {
        "navigate": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
    }

    def __init__(self) -> None:
        super().__init__(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self._snapshot: SystemSnapshot | None = None
        self._canvas = ExplorerCanvas()
        self._canvas.connect("navigate", lambda _canvas, name: self.emit("navigate", name))
        empty = Adw.StatusPage(
            icon_name="network-workgroup-symbolic",
            title=_("No Package Selected"),
            description=_("Select a package to see what it depends on and why it is installed."),
        )
        scroller = Gtk.ScrolledWindow(child=self._canvas, hexpand=True, vexpand=True)
        self.add_named(empty, "empty")
        self.add_named(scroller, "graph")

    def set_snapshot(self, snapshot: SystemSnapshot) -> None:
        self._snapshot = snapshot
        self.set_visible_child_name("empty")

    def show_package(self, name: str) -> None:
        snapshot = self._snapshot
        if snapshot is None or name not in snapshot.graph:
            return
        chains = snapshot.why(name)
        layout = build_explorer(snapshot.graph, name, chains)
        self._canvas.set_explorer(layout, _caption(snapshot.graph.package(name), bool(chains)))
        self.set_visible_child_name("graph")


def _caption(package: PackageInfo, has_chains: bool) -> str:
    """Explain the target when it has no why-chains to show."""
    reason = root_reason(package)
    if reason:
        return reason
    if not has_chains:
        return _("Orphan: nothing installed needs it.")
    return ""
