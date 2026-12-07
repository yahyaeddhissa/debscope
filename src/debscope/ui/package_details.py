"""Inspector page for an installed package: header, sizes and metadata."""

import logging

from gi.repository import Adw, Gio, GLib, Gtk, Pango

from debscope.core.models import OriginKind, PackageInfo
from debscope.core.package_filter import origin_text
from debscope.core.snapshot import SystemSnapshot
from debscope.core.units import format_size
from debscope.i18n import _, ngettext
from debscope.ui.package_relations import dependencies_group, why_group
from debscope.ui.rows import Navigate, package_expander, property_row

WEB_SCHEMES = ("https://", "http://")

log = logging.getLogger(__name__)


def build_package_details(snapshot: SystemSnapshot, name: str, navigate: Navigate) -> Gtk.Widget:
    """Return the inspector content for the installed package *name*."""
    package = snapshot.graph.package(name)
    page = Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL,
        spacing=24,
        margin_top=18,
        margin_bottom=18,
        margin_start=12,
        margin_end=12,
    )
    page.append(_header(package))
    page.append(_disk_usage_group(snapshot, package, navigate))
    page.append(why_group(snapshot, package, navigate))
    page.append(_details_group(package))
    page.append(dependencies_group(snapshot, package, navigate))
    return page


def _header(package: PackageInfo) -> Gtk.Widget:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    for text, css_class in (
        (package.name, "title-2"),
        (package.summary, "dim-label"),
        (" · ".join(_tags(package)), "caption-heading"),
    ):
        label = Gtk.Label(label=text, xalign=0.0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR)
        label.add_css_class(css_class)
        box.append(label)
    return box


def _tags(package: PackageInfo) -> list[str]:
    tags = [_("Manual") if package.is_manual else _("Auto")]
    if package.is_essential:
        tags.append(_("Essential"))
    if package.is_protected:
        tags.append(_("Protected"))
    if package.never_autoremove:
        tags.append(_("Never autoremoved"))
    if package.origin_kind is OriginKind.THIRD_PARTY:
        tags.append(_("Third-Party"))
    elif package.origin_kind is OriginKind.LOCAL:
        tags.append(_("Local / Obsolete"))
    return tags


def _disk_usage_group(
    snapshot: SystemSnapshot, package: PackageInfo, navigate: Navigate
) -> Adw.PreferencesGroup:
    group = Adw.PreferencesGroup(title=_("Disk Usage"))
    footprint = snapshot.footprints.of(package.name)
    freed = [
        name for name in snapshot.footprints.exclusive_members(package.name) if name != package.name
    ]
    subtitle = ngettext(
        "{size}, including {count} dependency nothing else needs",
        "{size}, including {count} dependencies nothing else needs",
        len(freed),
    ).format(size=format_size(footprint.exclusive_size), count=len(freed))
    if not freed:
        subtitle = _("{size}: no other package would be freed").format(
            size=format_size(footprint.exclusive_size)
        )

    def direct_size(name: str) -> str:
        return format_size(snapshot.graph.package(name).installed_size)

    group.add(property_row(_("Direct Size"), format_size(footprint.direct_size)))
    group.add(package_expander(_("True Footprint"), subtitle, freed, direct_size, navigate))
    group.add(_cascade_row(snapshot, package.name))
    return group


def _cascade_row(snapshot: SystemSnapshot, name: str) -> Adw.ActionRow:
    """Computed on request: for low-level libraries it can cover most of the system."""
    row = Adw.ActionRow(
        title=_("Cascade Removal"),
        subtitle=_("What apt-get purge --autoremove would remove"),
    )
    row.set_use_markup(False)
    button = Gtk.Button(label=_("Calculate"), valign=Gtk.Align.CENTER)

    def calculate(_button: Gtk.Button) -> None:
        cascade = snapshot.cascade(name)
        summary = _("{size}: removes {removed}, then {orphaned} more become unneeded")
        row.set_subtitle(
            summary.format(
                size=format_size(cascade.total_size),
                removed=len(cascade.removed),
                orphaned=len(cascade.orphaned),
            )
        )
        row.remove(button)

    button.connect("clicked", calculate)
    row.add_suffix(button)
    return row


def _details_group(package: PackageInfo) -> Adw.PreferencesGroup:
    group = Adw.PreferencesGroup(title=_("Details"))
    for title, value in (
        (_("Version"), package.version),
        (_("Architecture"), package.architecture),
        (_("Section"), package.section),
        (_("Priority"), package.priority),
        (_("Origin"), origin_text(package)),
        (_("Source Package"), package.source_name),
    ):
        group.add(property_row(title, value))
    group.add(_homepage_row(package.homepage))
    return group


def _homepage_row(url: str) -> Adw.ActionRow:
    row = property_row(_("Homepage"), url)
    # Package metadata is untrusted: only ever hand web URLs to the launcher.
    if url.startswith(WEB_SCHEMES):
        row.set_activatable(True)
        row.add_suffix(Gtk.Image(icon_name="adw-external-link-symbolic"))
        row.connect(
            "activated",
            lambda _row: Gtk.UriLauncher.new(url).launch(row.get_root(), None, _on_launched),
        )
    return row


def _on_launched(launcher: Gtk.UriLauncher, result: Gio.AsyncResult) -> None:
    try:
        launcher.launch_finish(result)
    except GLib.Error as error:
        log.warning("Could not open %s: %s", launcher.get_uri(), error.message)
