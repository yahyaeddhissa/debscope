"""Preferences dialog: appearance and analysis settings."""

from gi.repository import Adw, Gtk

from debscope.core.graph import DEFAULT_KEEP_KINDS
from debscope.core.models import DepKind
from debscope.core.settings import ColorScheme
from debscope.core.snapshot import SystemSnapshot
from debscope.i18n import _
from debscope.ui.origins_group import OriginsGroup
from debscope.ui.settings_store import SettingsStore

STYLE_LABELS = {
    ColorScheme.SYSTEM: _("System"),
    ColorScheme.LIGHT: _("Light"),
    ColorScheme.DARK: _("Dark"),
}

# Combo row positions for a keep override; None follows APT.
KEEP_CHOICES: tuple[bool | None, ...] = (None, True, False)


class PreferencesDialog(Adw.PreferencesDialog):
    """Changes apply immediately; analysis changes trigger a reload in the window."""

    def __init__(self, store: SettingsStore, snapshot: SystemSnapshot | None) -> None:
        super().__init__()
        self._store = store
        apt_keep_kinds = snapshot.apt_keep_kinds if snapshot else DEFAULT_KEEP_KINDS

        general = Adw.PreferencesPage(
            name="general", title=_("General"), icon_name="applications-system-symbolic"
        )
        general.add(self._appearance_group())
        analysis = Adw.PreferencesPage(
            name="analysis", title=_("Analysis"), icon_name="view-list-symbolic"
        )
        analysis.add(self._dependencies_group(apt_keep_kinds))
        analysis.add(OriginsGroup(store))
        self.add(general)
        self.add(analysis)

    def _appearance_group(self) -> Adw.PreferencesGroup:
        styles = Adw.ToggleGroup(valign=Gtk.Align.CENTER)
        for scheme, label in STYLE_LABELS.items():
            # A plain label child keeps its natural width; the built-in label ellipsizes.
            text = Gtk.Label(label=label, margin_start=6, margin_end=6)
            styles.add(Adw.Toggle(name=scheme.value, child=text))
        styles.set_active_name(self._store.current.color_scheme.value)
        styles.connect(
            "notify::active-name",
            lambda group, _param: self._store.update(
                color_scheme=ColorScheme(group.get_active_name())
            ),
        )
        row = Adw.ActionRow(title=_("Style"))
        if not Adw.StyleManager.get_default().get_system_supports_color_schemes():
            row.set_subtitle(
                _("Your desktop does not share its preference; it falls back to light.")
            )
        row.add_suffix(styles)
        group = Adw.PreferencesGroup(title=_("Appearance"))
        group.add(row)
        return group

    def _dependencies_group(self, apt_keep_kinds: frozenset[DepKind]) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(
            title=_("Dependencies"),
            description=_(
                "Which dependencies keep a package installed. Depends always do. This "
                "changes true footprints, orphans and why-installed chains."
            ),
        )
        settings = self._store.current
        group.add(
            self._keep_row(
                _("Recommended Packages"),
                DepKind.RECOMMENDS in apt_keep_kinds,
                settings.keep_recommends,
                "keep_recommends",
            )
        )
        group.add(
            self._keep_row(
                _("Suggested Packages"),
                DepKind.SUGGESTS in apt_keep_kinds,
                settings.keep_suggests,
                "keep_suggests",
            )
        )
        return group

    def _keep_row(
        self, title: str, apt_keeps: bool, current: bool | None, setting: str
    ) -> Adw.ComboRow:
        apt_choice = _("As APT (Keep)") if apt_keeps else _("As APT (Don't Keep)")
        choices = Gtk.StringList.new([apt_choice, _("Keep Installed"), _("Don't Keep")])
        row = Adw.ComboRow(title=title, model=choices)
        row.set_selected(KEEP_CHOICES.index(current))
        row.connect(
            "notify::selected",
            lambda combo, _param: self._store.update(
                **{setting: KEEP_CHOICES[combo.get_selected()]}
            ),
        )
        return row
