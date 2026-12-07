"""Header bar with the view switcher, reload button, main menu and inspector toggle."""

from gi.repository import Adw, Gio, GObject, Gtk

from debscope.i18n import _


def build_header(views: Adw.ViewStack, split: Adw.OverlaySplitView) -> Adw.HeaderBar:
    """Return the window's header bar; buttons use window and app actions."""
    header = Adw.HeaderBar(
        title_widget=Adw.ViewSwitcher(stack=views, policy=Adw.ViewSwitcherPolicy.WIDE)
    )
    header.pack_start(
        Gtk.Button(
            icon_name="view-refresh-symbolic",
            action_name="win.refresh",
            tooltip_text=_("Reload Package Data"),
        )
    )
    header.pack_end(
        Gtk.MenuButton(
            icon_name="open-menu-symbolic",
            menu_model=_primary_menu(),
            primary=True,
            tooltip_text=_("Main Menu"),
        )
    )
    inspector_toggle = Gtk.ToggleButton(
        icon_name="sidebar-show-right-symbolic", tooltip_text=_("Toggle Inspector")
    )
    split.bind_property(
        "show-sidebar",
        inspector_toggle,
        "active",
        GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE,
    )
    header.pack_end(inspector_toggle)
    return header


def _primary_menu() -> Gio.Menu:
    section = Gio.Menu()
    section.append(_("_Preferences"), "app.preferences")
    section.append(_("_Keyboard Shortcuts"), "app.shortcuts")
    section.append(_("_About debscope"), "app.about")
    menu = Gio.Menu()
    menu.append_section(None, section)
    return menu
