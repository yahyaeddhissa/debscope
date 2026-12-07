"""Keyboard shortcuts overview, built from the application's registered accelerators."""

from gi.repository import Adw, Gtk

from debscope.i18n import _

SHORTCUT_GROUPS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (
        _("Packages"),
        (
            (_("Search"), "win.search"),
            (_("Reload Package Data"), "win.refresh"),
            (_("Toggle Inspector"), "win.toggle-inspector"),
        ),
    ),
    (
        _("General"),
        (
            (_("Preferences"), "app.preferences"),
            (_("Keyboard Shortcuts"), "app.shortcuts"),
            (_("Quit"), "app.quit"),
        ),
    ),
)


class ShortcutsDialog(Adw.Dialog):
    """Lists accelerators as registered on *application*, so it never goes stale."""

    def __init__(self, application: Adw.Application) -> None:
        super().__init__(title=_("Keyboard Shortcuts"), content_width=420)
        page = Adw.PreferencesPage()
        for title, shortcuts in SHORTCUT_GROUPS:
            group = Adw.PreferencesGroup(title=title)
            for label, action_name in shortcuts:
                accelerators = application.get_accels_for_action(action_name)
                row = Adw.ActionRow(title=label)
                row.add_suffix(
                    Gtk.ShortcutLabel(accelerator=" ".join(accelerators), valign=Gtk.Align.CENTER)
                )
                group.add(row)
            page.add(group)
        toolbar = Adw.ToolbarView(content=page)
        toolbar.add_top_bar(Adw.HeaderBar())
        self.set_child(toolbar)
