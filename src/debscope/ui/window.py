"""Main window: header bar, view stack, package lists and inspector sidebar."""

from collections.abc import Callable
from typing import Any, TypeVar

from gi.repository import Adw, Gio, GLib, Gtk

from debscope.core.package_filter import (
    AuditFilter,
    audit_counts,
    audit_members,
    search_terms,
)
from debscope.core.settings import ANALYSIS_FIELDS
from debscope.core.snapshot import SystemSnapshot
from debscope.i18n import _
from debscope.ui.dependency_page import DependencyPage
from debscope.ui.filter_bar import FilterBar
from debscope.ui.header import build_header
from debscope.ui.inspector import Inspector
from debscope.ui.package_list import PackageList
from debscope.ui.residual_list import ResidualList
from debscope.ui.settings_store import SettingsStore
from debscope.ui.snapshot_loader import load_snapshot_async
from debscope.ui.treemap_page import TreemapPage

NARROW_LAYOUT = "max-width: 860sp"

T = TypeVar("T")


class MainWindow(Adw.ApplicationWindow):
    """Owns the current snapshot and routes selections between widgets."""

    def __init__(self, settings: SettingsStore, **kwargs: Any) -> None:
        saved = settings.current
        super().__init__(
            title="debscope",
            default_width=saved.window_width,
            default_height=saved.window_height,
            maximized=saved.window_maximized,
            **kwargs,
        )
        self.set_size_request(360, 480)
        self._settings = settings
        self._snapshot: SystemSnapshot | None = None
        self._is_loading = False
        self._reload_pending = False
        self._selected_package: str | None = None
        self._members: dict[AuditFilter, frozenset[str] | None] = {}
        self._filter_bar = FilterBar()
        self._packages = PackageList()
        self._residuals = ResidualList()
        self._inspector = Inspector()
        self._list_stack = self._build_list_stack()
        self._views = Adw.ViewStack()
        self._views.add_titled_with_icon(
            self._build_packages_page(), "packages", _("Packages"), "view-list-symbolic"
        )
        self._treemap = TreemapPage()
        self._views.add_titled_with_icon(
            self._treemap, "treemap", _("Treemap"), "view-grid-symbolic"
        )
        self._explorer = DependencyPage()
        self._views.add_titled_with_icon(
            self._explorer, "dependencies", _("Dependencies"), "network-workgroup-symbolic"
        )
        self._switcher = Adw.ViewSwitcher(stack=self._views, policy=Adw.ViewSwitcherPolicy.WIDE)
        self._switcher_bar = Adw.ViewSwitcherBar(stack=self._views)
        self._split = Adw.OverlaySplitView(
            content=self._views,
            sidebar=self._inspector,
            sidebar_position=Gtk.PackType.END,
            min_sidebar_width=340,
            max_sidebar_width=460,
            show_sidebar=saved.show_inspector,
        )
        self._loading = Adw.StatusPage(title=_("Loading Packages…"))
        self._loading.set_paintable(Adw.SpinnerPaintable(widget=self._loading))
        self._error = self._build_error_page()
        self._pages = self._build_pages()
        toolbar = Adw.ToolbarView(content=self._pages)
        toolbar.add_top_bar(build_header(self._switcher, self._split))
        toolbar.add_bottom_bar(self._switcher_bar)
        self.set_content(toolbar)
        self._add_narrow_breakpoint()
        self._install_actions()
        self._connect_signals()
        self.refresh()

    def _build_pages(self) -> Gtk.Stack:
        """Top-level pages: loading spinner, load error, and the main split view."""
        pages = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        pages.add_named(self._loading, "loading")
        pages.add_named(self._error, "error")
        pages.add_named(self._split, "main")
        return pages

    def _build_packages_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        page.append(self._filter_bar)
        page.append(Gtk.Separator())
        page.append(self._list_stack)
        return page

    def _build_list_stack(self) -> Gtk.Stack:
        no_results = Adw.StatusPage(
            icon_name="edit-find-symbolic",
            title=_("No Matching Packages"),
            description=_("Try another filter or search term."),
        )
        stack = Gtk.Stack(vexpand=True)
        stack.add_named(self._packages, "packages")
        stack.add_named(self._residuals, "residual")
        stack.add_named(no_results, "empty")
        return stack

    def _build_error_page(self) -> Adw.StatusPage:
        retry = Gtk.Button(label=_("Retry"), action_name="win.refresh", halign=Gtk.Align.CENTER)
        retry.add_css_class("pill")
        retry.add_css_class("suggested-action")
        return Adw.StatusPage(
            icon_name="dialog-error-symbolic",
            title=_("Could Not Read the Package Database"),
            child=retry,
        )

    def _add_narrow_breakpoint(self) -> None:
        breakpoint_ = Adw.Breakpoint.new(Adw.BreakpointCondition.parse(NARROW_LAYOUT))
        breakpoint_.add_setter(self._split, "collapsed", True)
        breakpoint_.add_setter(self._switcher, "visible", False)
        breakpoint_.add_setter(self._switcher_bar, "reveal", True)
        self.add_breakpoint(breakpoint_)

    def _install_actions(self) -> None:
        self._refresh_action = Gio.SimpleAction.new("refresh", None)
        self._refresh_action.connect("activate", lambda *_args: self.refresh())
        search = Gio.SimpleAction.new("search", None)
        search.connect("activate", lambda *_args: self._filter_bar.search_entry.grab_focus())
        toggle_inspector = Gio.SimpleAction.new("toggle-inspector", None)
        toggle_inspector.connect(
            "activate",
            lambda *_args: self._split.set_show_sidebar(not self._split.get_show_sidebar()),
        )
        for action in (self._refresh_action, search, toggle_inspector):
            self.add_action(action)

    def _connect_signals(self) -> None:
        self._filter_bar.connect("changed", lambda _bar: self._apply_filters())
        self._packages.connect(
            "item-selected", lambda _list, item: self._show_package(item.package.name)
        )
        self._residuals.connect(
            "item-selected",
            lambda _list, item: self._reveal(self._inspector.show_residual, item.residual),
        )
        self._inspector.connect("navigate", lambda _inspector, name: self.navigate(name))
        self._treemap.connect("package-selected", lambda _page, name: self.navigate(name))
        self._explorer.connect("navigate", lambda _page, name: self.navigate(name))
        self._settings.connect("changed", self._on_setting_changed)
        self.connect("close-request", self._on_close_request)

    @property
    def snapshot(self) -> SystemSnapshot | None:
        """The package data currently shown, if loaded."""
        return self._snapshot

    def refresh(self) -> None:
        """Reload package data in the background, keeping the selection if possible."""
        if self._is_loading:
            self._reload_pending = True
            return
        self._is_loading = True
        self._refresh_action.set_enabled(False)
        self._loading.set_description(None)
        self._pages.set_visible_child_name("loading")
        load_snapshot_async(
            self._settings.current, self._on_progress, self._on_loaded, self._on_failed
        )

    def navigate(self, name: str) -> None:
        """Select an installed package, widening the filter if it is hidden."""
        if self._snapshot is None or name not in self._snapshot.graph:
            return
        hidden = self._filter_bar.audit is AuditFilter.RESIDUAL or not self._packages.is_visible(
            name, self._snapshot
        )
        if hidden:
            self._filter_bar.reset()
            self._apply_filters()
        if not self._packages.select(name):
            self._show_package(name)

    def _on_progress(self, message: str) -> None:
        self._loading.set_description(GLib.markup_escape_text(message))

    def _on_loaded(self, snapshot: SystemSnapshot) -> None:
        self._snapshot = snapshot
        self._members = {audit: audit_members(snapshot, audit) for audit in AuditFilter}
        self._filter_bar.set_counts(audit_counts(snapshot))
        self._packages.set_snapshot(snapshot)
        self._residuals.set_residuals(snapshot.residuals)
        self._inspector.set_snapshot(snapshot)
        self._treemap.set_snapshot(snapshot)
        self._explorer.set_snapshot(snapshot)
        self._apply_filters()
        self._pages.set_visible_child_name("main")
        self._finish_loading()
        if self._selected_package is not None:
            self.navigate(self._selected_package)

    def _on_failed(self, message: str) -> None:
        self._error.set_description(GLib.markup_escape_text(message))
        self._pages.set_visible_child_name("error")
        self._finish_loading()

    def _finish_loading(self) -> None:
        """Re-enable reloading, and reload once more if settings changed meanwhile."""
        self._is_loading = False
        self._refresh_action.set_enabled(True)
        if self._reload_pending:
            self._reload_pending = False
            self.refresh()

    def _on_setting_changed(self, _store: SettingsStore, name: str) -> None:
        if name in ANALYSIS_FIELDS:
            self.refresh()

    def _on_close_request(self, _window: Adw.ApplicationWindow) -> bool:
        width, height = self.get_default_size()
        state: dict[str, Any] = {"window_maximized": self.is_maximized()}
        if not self.is_maximized():
            state |= {"window_width": width, "window_height": height}
        # A collapsed (narrow) layout hides the inspector by itself; don't record that.
        if not self._split.get_collapsed():
            state["show_inspector"] = self._split.get_show_sidebar()
        self._settings.update(**state)
        return False

    def _apply_filters(self) -> None:
        audit = self._filter_bar.audit
        terms = search_terms(self._filter_bar.search_text)
        if audit is AuditFilter.RESIDUAL:
            self._residuals.set_terms(terms)
            visible, page = self._residuals.visible_count, "residual"
        else:
            self._packages.set_filter(self._members.get(audit), terms)
            visible, page = self._packages.visible_count, "packages"
        self._list_stack.set_visible_child_name(page if visible else "empty")

    def _show_package(self, name: str) -> None:
        self._selected_package = name
        self._treemap.set_selected(name)
        self._explorer.show_package(name)
        self._reveal(self._inspector.show_package, name)

    def _reveal(self, show: Callable[[T], None], value: T) -> None:
        """Fill the inspector and slide it in when the layout is narrow."""
        show(value)
        if self._split.get_collapsed():
            self._split.set_show_sidebar(True)
