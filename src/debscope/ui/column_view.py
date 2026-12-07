"""Generic filtered, sortable Gtk.ColumnView with text columns."""

from collections.abc import Callable, Iterable
from typing import Any, ClassVar

from gi.repository import Gio, GObject, Gtk, Pango

ItemPredicate = Callable[[Any], bool]


class FilteredColumnView(Gtk.ScrolledWindow):
    """Store -> filter -> column sorter -> single selection -> column view.

    Subclasses add columns and decide which items pass the filter; this class
    owns the model plumbing and reports selections via ``item-selected``.
    """

    __gsignals__: ClassVar[dict[str, Any]] = {
        "item-selected": (GObject.SignalFlags.RUN_FIRST, None, (GObject.Object,)),
    }

    def __init__(self, item_type: type[GObject.Object], accepts: ItemPredicate) -> None:
        super().__init__(vexpand=True, hexpand=True)
        self._store = Gio.ListStore(item_type=item_type)
        self._filter = Gtk.CustomFilter.new(lambda item, *_data: accepts(item))
        filtered = Gtk.FilterListModel(model=self._store, filter=self._filter)
        self._view = Gtk.ColumnView(css_classes=["data-table"])
        self._sorted = Gtk.SortListModel(model=filtered, sorter=self._view.get_sorter())
        self._selection = Gtk.SingleSelection(
            model=self._sorted, autoselect=False, can_unselect=True
        )
        self._selection.connect("notify::selected-item", self._on_selection_changed)
        self._view.set_model(self._selection)
        self.set_child(self._view)

    @property
    def visible_count(self) -> int:
        """Number of items that pass the current filter."""
        return int(self._sorted.get_n_items())

    def add_text_column(
        self,
        title: str,
        text_of: Callable[[Any], str],
        sort_key: Callable[[Any], Any],
        *,
        numeric: bool = False,
        expand: bool = False,
    ) -> Gtk.ColumnViewColumn:
        """Append a sortable, resizable column showing ``text_of(item)``."""
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", _setup_label, numeric)
        factory.connect("bind", _bind_label, text_of)
        column = Gtk.ColumnViewColumn(title=title, factory=factory, expand=expand, resizable=True)
        column.set_sorter(Gtk.CustomSorter.new(_compare_by(sort_key)))
        self._view.append_column(column)
        return column

    def sort_by(self, column: Gtk.ColumnViewColumn, descending: bool) -> None:
        """Set the initial sort column and direction."""
        direction = Gtk.SortType.DESCENDING if descending else Gtk.SortType.ASCENDING
        self._view.sort_by_column(column, direction)

    def set_items(self, items: Iterable[GObject.Object]) -> None:
        """Replace all items in one model change, dropping the selection."""
        self._selection.unselect_all()
        new_items = list(items)
        self._store.splice(0, self._store.get_n_items(), new_items)

    def refilter(self) -> None:
        """Re-run the filter after the subclass changed its criteria."""
        self._filter.changed(Gtk.FilterChange.DIFFERENT)

    def select_first(self, predicate: ItemPredicate) -> bool:
        """Select and scroll to the first visible item matching *predicate*."""
        for position in range(self._sorted.get_n_items()):
            if predicate(self._sorted.get_item(position)):
                self._selection.set_selected(position)
                self._view.scroll_to(position, None, Gtk.ListScrollFlags.NONE, None)
                return True
        return False

    def _on_selection_changed(self, selection: Gtk.SingleSelection, _param: Any) -> None:
        item = selection.get_selected_item()
        if item is not None:
            self.emit("item-selected", item)


def _setup_label(_factory: Gtk.SignalListItemFactory, list_item: Any, numeric: bool) -> None:
    label = Gtk.Label(xalign=1.0 if numeric else 0.0, ellipsize=Pango.EllipsizeMode.END)
    if numeric:
        label.add_css_class("numeric")
    list_item.set_child(label)


def _bind_label(
    _factory: Gtk.SignalListItemFactory, list_item: Any, text_of: Callable[[Any], str]
) -> None:
    list_item.get_child().set_text(text_of(list_item.get_item()))


def _compare_by(sort_key: Callable[[Any], Any]) -> Callable[..., int]:
    def compare(left: Any, right: Any, *_data: Any) -> int:
        left_key, right_key = sort_key(left), sort_key(right)
        return int(left_key > right_key) - int(left_key < right_key)

    return compare
