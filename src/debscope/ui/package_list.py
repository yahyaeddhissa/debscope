"""Sortable table of installed packages."""

from gi.repository import Gtk

from debscope.core.package_filter import origin_text, package_matches
from debscope.core.snapshot import SystemSnapshot
from debscope.core.units import format_size
from debscope.i18n import _
from debscope.ui.column_view import FilteredColumnView
from debscope.ui.list_items import PackageItem


class PackageList(FilteredColumnView):
    """Installed packages, sorted by true footprint until the user picks a column."""

    def __init__(self) -> None:
        super().__init__(PackageItem, self._accepts)
        self._members: frozenset[str] | None = None
        self._terms: tuple[str, ...] = ()
        footprint_column = self._add_columns()
        self.sort_by(footprint_column, descending=True)

    def _add_columns(self) -> Gtk.ColumnViewColumn:
        """Add every column and return the default sort column."""
        self.add_text_column(_("Package"), _name_key, _name_key, expand=True)
        self.add_text_column(
            _("Section"), lambda item: item.package.section, lambda item: item.package.section
        )
        self.add_text_column(_("Install"), _install_text, _install_text)
        self.add_text_column(_("Origin"), _origin_text, _origin_text)
        self.add_text_column(
            _("Direct"),
            lambda item: format_size(item.footprint.direct_size),
            lambda item: (item.footprint.direct_size, item.package.name),
            numeric=True,
        )
        return self.add_text_column(
            _("True Footprint"),
            lambda item: format_size(item.footprint.exclusive_size),
            lambda item: (item.footprint.exclusive_size, item.package.name),
            numeric=True,
        )

    def set_snapshot(self, snapshot: SystemSnapshot) -> None:
        """Show every installed package of *snapshot*."""
        footprints = snapshot.footprints
        self.set_items(
            PackageItem(package, footprints.of(package.name))
            for package in snapshot.graph.packages()
        )

    def set_filter(self, members: frozenset[str] | None, terms: tuple[str, ...]) -> None:
        """Show only *members* (None: all) whose metadata matches every search term."""
        self._members = members
        self._terms = terms
        self.refilter()

    def is_visible(self, name: str, snapshot: SystemSnapshot) -> bool:
        """True if the current filter shows the installed package *name*."""
        if self._members is not None and name not in self._members:
            return False
        return package_matches(snapshot.graph.package(name), self._terms)

    def select(self, name: str) -> bool:
        """Select the package *name* if it is visible."""
        return self.select_first(lambda item: item.package.name == name)

    def _accepts(self, item: PackageItem) -> bool:
        if self._members is not None and item.package.name not in self._members:
            return False
        return package_matches(item.package, self._terms)


def _name_key(item: PackageItem) -> str:
    return item.package.name


def _install_text(item: PackageItem) -> str:
    return _("Manual") if item.package.is_manual else _("Auto")


def _origin_text(item: PackageItem) -> str:
    return origin_text(item.package)
