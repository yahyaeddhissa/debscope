"""Inspector groups for "why installed?" chains and dependency lists."""

from gi.repository import Adw, GLib, Gtk

from debscope.core.models import DependencyChain, DepKind, PackageInfo
from debscope.core.snapshot import SystemSnapshot
from debscope.core.units import format_size
from debscope.i18n import _, ngettext
from debscope.ui.rows import Navigate, package_expander


def why_group(
    snapshot: SystemSnapshot, package: PackageInfo, navigate: Navigate
) -> Adw.PreferencesGroup:
    """Explain why *package* is installed, with clickable dependency chains."""
    group = Adw.PreferencesGroup(title=_("Why Is This Installed?"))
    reason = _root_reason(package)
    if reason:
        group.add(_text_row(reason))
        return group
    chains = snapshot.why(package.name)
    if not chains:
        group.add(_text_row(_("Nothing needs it: no root package depends on it (orphan).")))
    for chain in chains:
        group.add(_chain_row(chain, navigate))
    return group


def _root_reason(package: PackageInfo) -> str:
    """Why APT keeps a root package by itself, or "" for other packages."""
    if package.is_manual:
        return _("Installed manually.")
    if package.is_essential:
        return _("Essential package: APT always keeps it installed.")
    if package.is_protected:
        return _("Protected package: APT always keeps it installed.")
    if package.never_autoremove:
        return _("Kept by APT::NeverAutoRemove (for example a protected kernel).")
    return ""


def _text_row(text: str) -> Adw.PreferencesRow:
    label = Gtk.Label(label=text, xalign=0.0, wrap=True)
    return _padded_row(label)


def _chain_row(chain: DependencyChain, navigate: Navigate) -> Adw.PreferencesRow:
    """One chain as wrapped text whose package names are links."""
    parts = [_link(chain.packages[0])]
    for kind, name in zip(chain.kinds, chain.packages[1:], strict=True):
        arrow = " → " if kind is DepKind.DEPENDS else f" →<i>[{kind.name.title()}]</i> "
        parts.append(arrow + _link(name))
    label = Gtk.Label(label="".join(parts), use_markup=True, xalign=0.0, wrap=True)

    def on_activate_link(_label: Gtk.Label, uri: str) -> bool:
        navigate(uri)
        return True  # never let GTK open package names as URIs

    label.connect("activate-link", on_activate_link)
    return _padded_row(label)


def _link(name: str) -> str:
    escaped = GLib.markup_escape_text(name)
    return f'<a href="{escaped}">{escaped}</a>'


def _padded_row(child: Gtk.Widget) -> Adw.PreferencesRow:
    """Only PreferencesRow children land inside the group's boxed list."""
    child.set_margin_top(12)
    child.set_margin_bottom(12)
    child.set_margin_start(12)
    child.set_margin_end(12)
    return Adw.PreferencesRow(child=child, activatable=False)


def dependencies_group(
    snapshot: SystemSnapshot, package: PackageInfo, navigate: Navigate
) -> Adw.PreferencesGroup:
    """Installed packages this one depends on, recommends and suggests."""
    group = Adw.PreferencesGroup(
        title=_("Dependencies"), description=_("Only installed packages are listed.")
    )

    def direct_size(name: str) -> str:
        return format_size(snapshot.graph.package(name).installed_size)

    for title, names in (
        (_("Depends"), package.hard_depends),
        (_("Recommends"), package.recommends),
        (_("Suggests"), package.suggests),
    ):
        count = ngettext("{count} package", "{count} packages", len(names))
        subtitle = count.format(count=len(names))
        group.add(package_expander(title, subtitle, sorted(names), direct_size, navigate))
    return group
