"""Preferences group for adding repository origins that count as official."""

from gi.repository import Adw, Gtk

from debscope.core.origins import load_origin_names
from debscope.i18n import _, ngettext
from debscope.ui.settings_store import SettingsStore


class OriginsGroup(Adw.PreferencesGroup):
    """Lists configured origins and edits the user's extra ones."""

    def __init__(self, store: SettingsStore) -> None:
        super().__init__(
            title=_("Official Origins"),
            description=_(
                "Packages from these repositories are not reported as third-party. "
                "Use the Origin value shown by \u201capt-cache policy\u201d."
            ),
        )
        self._store = store
        self._configured = load_origin_names()
        self._extra_rows: list[Adw.ActionRow] = []
        self.add(self._configured_row())
        self._entry = Adw.EntryRow(title=_("Add Origin"), show_apply_button=True)
        self._entry.connect("apply", self._on_apply)
        self.add(self._entry)
        self._show_extra_origins()

    def _configured_row(self) -> Adw.ExpanderRow:
        count = len(self._configured)
        expander = Adw.ExpanderRow(
            title=_("Built-in and origins.toml"),
            subtitle=ngettext("{count} origin", "{count} origins", count).format(count=count),
        )
        for name in self._configured:
            row = Adw.ActionRow(title=name)
            row.set_use_markup(False)
            expander.add_row(row)
        return expander

    def _show_extra_origins(self) -> None:
        for row in self._extra_rows:
            self.remove(row)
        self._extra_rows = [self._extra_row(name) for name in self._store.current.extra_origins]
        for row in self._extra_rows:
            self.add(row)

    def _extra_row(self, name: str) -> Adw.ActionRow:
        row = Adw.ActionRow(title=name)
        row.set_use_markup(False)
        remove = Gtk.Button(
            icon_name="user-trash-symbolic",
            valign=Gtk.Align.CENTER,
            tooltip_text=_("Remove"),
            css_classes=["flat"],
        )
        remove.connect("clicked", lambda _button: self._remove(name))
        row.add_suffix(remove)
        return row

    def _on_apply(self, entry: Adw.EntryRow) -> None:
        name = entry.get_text().strip()
        known = {origin.casefold() for origin in self._configured}
        known |= {origin.casefold() for origin in self._store.current.extra_origins}
        if name and name.casefold() not in known:
            self._store.update(extra_origins=(*self._store.current.extra_origins, name))
            self._show_extra_origins()
        entry.set_text("")

    def _remove(self, name: str) -> None:
        remaining = tuple(origin for origin in self._store.current.extra_origins if origin != name)
        self._store.update(extra_origins=remaining)
        self._show_extra_origins()
