"""Row builders shared by the inspector pages.

Rows disable Pango markup because titles and subtitles carry package
metadata, which may contain ``&`` or ``<``.
"""

from collections.abc import Callable, Sequence

from gi.repository import Adw, Gtk

Navigate = Callable[[str], None]


def property_row(title: str, value: str) -> Adw.ActionRow:
    """A label/value row whose value can be selected and copied."""
    row = Adw.ActionRow(title=title, subtitle=value or "—", subtitle_selectable=True)
    row.set_use_markup(False)
    row.add_css_class("property")
    return row


def package_row(name: str, detail: str, navigate: Navigate) -> Adw.ActionRow:
    """An activatable row that opens package *name* in the inspector."""
    row = Adw.ActionRow(title=name, subtitle=detail, activatable=True)
    row.set_use_markup(False)
    row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
    row.connect("activated", lambda _row: navigate(name))
    return row


def package_expander(
    title: str,
    subtitle: str,
    names: Sequence[str],
    detail_of: Callable[[str], str],
    navigate: Navigate,
) -> Adw.ExpanderRow:
    """An expander listing navigable packages; disabled when *names* is empty."""
    expander = Adw.ExpanderRow(title=title, subtitle=subtitle)
    expander.set_use_markup(False)
    expander.set_enable_expansion(bool(names))
    for name in names:
        expander.add_row(package_row(name, detail_of(name), navigate))
    return expander
