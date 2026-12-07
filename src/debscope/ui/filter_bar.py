"""Quick audit filters and the search entry above the package list."""

from collections.abc import Mapping
from typing import Any, ClassVar

from gi.repository import Adw, GObject, Gtk

from debscope.core.package_filter import AuditFilter
from debscope.i18n import _

FILTER_LABELS: dict[AuditFilter, str] = {
    AuditFilter.ALL: _("All"),
    AuditFilter.MANUAL: _("Manual Apps"),
    AuditFilter.ORPHANS: _("Orphans"),
    AuditFilter.THIRD_PARTY: _("Third-Party"),
    AuditFilter.RESIDUAL: _("Residual Configs"),
}


class FilterBar(Adw.WrapBox):
    """Emits ``changed`` whenever the audit filter or the search text changes."""

    __gsignals__: ClassVar[dict[str, Any]] = {
        "changed": (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self) -> None:
        super().__init__(
            child_spacing=12,
            line_spacing=6,
            margin_top=6,
            margin_bottom=6,
            margin_start=12,
            margin_end=12,
        )
        self._toggles = Adw.ToggleGroup()
        self._labels: dict[AuditFilter, Gtk.Label] = {}
        for audit, text in FILTER_LABELS.items():
            # Plain labels never ellipsize, so the scroller below gets their full width.
            self._labels[audit] = Gtk.Label(label=text, margin_start=6, margin_end=6)
            self._toggles.add(Adw.Toggle(name=audit.value, child=self._labels[audit]))
        self._toggles.set_active_name(AuditFilter.ALL.value)
        self._toggles.connect("notify::active-name", self._emit_changed)
        toggle_scroller = Gtk.ScrolledWindow(
            child=self._toggles,
            vscrollbar_policy=Gtk.PolicyType.NEVER,
            propagate_natural_width=True,
        )
        self.search_entry = Gtk.SearchEntry(
            placeholder_text=_("Search name, summary, section or origin"), width_chars=32
        )
        self.search_entry.connect("search-changed", self._emit_changed)
        self.append(toggle_scroller)
        self.append(self.search_entry)

    @property
    def audit(self) -> AuditFilter:
        """The selected quick filter."""
        return AuditFilter(self._toggles.get_active_name())

    @property
    def search_text(self) -> str:
        """The current search text, as typed."""
        return str(self.search_entry.get_text())

    def set_counts(self, counts: Mapping[AuditFilter, int]) -> None:
        """Show the number of entries behind each filter in its label."""
        for audit, text in FILTER_LABELS.items():
            count_text = _("{label} ({count})").format(label=text, count=counts[audit])
            self._labels[audit].set_label(count_text)

    def reset(self) -> None:
        """Select "All" and clear the search text."""
        self._toggles.set_active_name(AuditFilter.ALL.value)
        self.search_entry.set_text("")

    def _emit_changed(self, *_args: Any) -> None:
        self.emit("changed")
