"""Inspector sidebar showing the selected package or residual config."""

from typing import Any, ClassVar

from gi.repository import Adw, GObject, Gtk

from debscope.core.models import ResidualPackage
from debscope.core.snapshot import SystemSnapshot
from debscope.i18n import _
from debscope.ui.package_details import build_package_details
from debscope.ui.residual_details import build_residual_details


class Inspector(Gtk.Stack):
    """Emits ``navigate`` with a package name when a package link is clicked."""

    __gsignals__: ClassVar[dict[str, Any]] = {
        "navigate": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
    }

    def __init__(self) -> None:
        super().__init__(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self._snapshot: SystemSnapshot | None = None
        placeholder = Adw.StatusPage(
            icon_name="system-search-symbolic",
            title=_("No Package Selected"),
            description=_("Select a package to see its details."),
        )
        placeholder.add_css_class("compact")
        self._scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.add_named(placeholder, "empty")
        self.add_named(self._scroller, "details")

    def set_snapshot(self, snapshot: SystemSnapshot) -> None:
        """Use *snapshot* for future lookups and clear the current page."""
        self._snapshot = snapshot
        self.set_visible_child_name("empty")
        self._scroller.set_child(None)

    def show_package(self, name: str) -> None:
        """Show details of the installed package *name*."""
        if self._snapshot is None or name not in self._snapshot.graph:
            return
        self._show(build_package_details(self._snapshot, name, self._navigate))

    def show_residual(self, residual: ResidualPackage) -> None:
        """Show the leftover configuration files of *residual*."""
        self._show(build_residual_details(residual))

    def _show(self, content: Gtk.Widget) -> None:
        self._scroller.set_child(content)
        self._scroller.get_vadjustment().set_value(0)
        self.set_visible_child_name("details")

    def _navigate(self, name: str) -> None:
        self.emit("navigate", name)
