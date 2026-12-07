"""Application object and the ``debscope`` entry point."""

import os
import sys
from collections.abc import Callable

from gi.repository import Adw, Gio, Gtk

from debscope import APP_ID, __version__
from debscope.core.settings import ColorScheme
from debscope.i18n import _
from debscope.ui.preferences import PreferencesDialog
from debscope.ui.settings_store import SettingsStore
from debscope.ui.shortcuts_dialog import ShortcutsDialog
from debscope.ui.window import MainWindow

ACCELERATORS: dict[str, list[str]] = {
    "app.quit": ["<Control>q"],
    "app.preferences": ["<Control>comma"],
    "app.shortcuts": ["<Control>question"],
    "win.refresh": ["F5", "<Control>r"],
    "win.search": ["<Control>f"],
    "win.toggle-inspector": ["F9"],
}

ADW_COLOR_SCHEMES = {
    ColorScheme.SYSTEM: Adw.ColorScheme.DEFAULT,
    ColorScheme.LIGHT: Adw.ColorScheme.FORCE_LIGHT,
    ColorScheme.DARK: Adw.ColorScheme.FORCE_DARK,
}

HOMEPAGE = "https://github.com/yahyaeddhissa/debscope"


class DebscopeApplication(Adw.Application):
    """Single-window application; a second launch focuses the existing window."""

    def __init__(self) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.settings = SettingsStore()
        self.settings.connect("changed", self._on_setting_changed)

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        self._apply_color_scheme()
        actions: dict[str, Callable[[], None]] = {
            "quit": self.quit,
            "preferences": self._show_preferences,
            "shortcuts": lambda: ShortcutsDialog(self).present(self.get_active_window()),
            "about": self._show_about,
        }
        for name, callback in actions.items():
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda _action, _param, run=callback: run())
            self.add_action(action)
        for action_name, accelerators in ACCELERATORS.items():
            self.set_accels_for_action(action_name, accelerators)

    def do_activate(self) -> None:
        window = self.get_active_window() or MainWindow(application=self, settings=self.settings)
        window.present()

    def _on_setting_changed(self, _store: SettingsStore, name: str) -> None:
        if name == "color_scheme":
            self._apply_color_scheme()

    def _apply_color_scheme(self) -> None:
        scheme = ADW_COLOR_SCHEMES[self.settings.current.color_scheme]
        Adw.StyleManager.get_default().set_color_scheme(scheme)

    def _show_preferences(self) -> None:
        window = self.get_active_window()
        snapshot = window.snapshot if isinstance(window, MainWindow) else None
        PreferencesDialog(self.settings, snapshot).present(window)

    def _show_about(self) -> None:
        about = Adw.AboutDialog(
            application_name="debscope",
            application_icon=APP_ID,
            version=__version__,
            developer_name="Yahya Eddhissa",
            comments=_("Visualize, audit and safely clean installed Debian packages."),
            website=HOMEPAGE,
            issue_url=f"{HOMEPAGE}/issues",
            license_type=Gtk.License.GPL_3_0,
        )
        about.present(self.get_active_window())


def main(argv: list[str] | None = None) -> int:
    """Run the GUI and return its exit status."""
    if os.geteuid() == 0:
        message = _("debscope: do not run the GUI as root; removals are authorized via pkexec.")
        print(message, file=sys.stderr)
        return 1
    return int(DebscopeApplication().run(sys.argv if argv is None else argv))
