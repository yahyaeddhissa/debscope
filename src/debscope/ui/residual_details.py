"""Inspector page for a residual-config package."""

from gi.repository import Adw, Gtk, Pango

from debscope.core.models import ResidualPackage
from debscope.i18n import _
from debscope.ui.residual_list import residual_size_text
from debscope.ui.rows import property_row


def build_residual_details(residual: ResidualPackage) -> Gtk.Widget:
    """Return the inspector content for a removed package with leftover conffiles."""
    page = Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL,
        spacing=24,
        margin_top=18,
        margin_bottom=18,
        margin_start=12,
        margin_end=12,
    )
    header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    for text, css_class in (
        (residual.name, "title-2"),
        (_("Removed; configuration files remain on disk."), "dim-label"),
    ):
        label = Gtk.Label(label=text, xalign=0.0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR)
        label.add_css_class(css_class)
        header.append(label)
    page.append(header)

    files = Adw.PreferencesGroup(title=_("Configuration Files"))
    files.add(property_row(_("Total Size"), residual_size_text(residual)))
    for path in residual.conffiles:
        row = Adw.ActionRow(title=path, title_selectable=True)
        row.set_use_markup(False)
        files.add(row)
    page.append(files)
    return page
