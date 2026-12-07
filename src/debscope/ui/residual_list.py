"""Table of removed packages that still leave configuration files behind."""

from debscope.core.models import ResidualPackage
from debscope.core.package_filter import residual_matches
from debscope.core.units import format_size
from debscope.i18n import _
from debscope.ui.column_view import FilteredColumnView
from debscope.ui.list_items import ResidualItem


def residual_size_text(residual: ResidualPackage) -> str:
    """Size of the remaining conffiles; "≥" marks files that could not be read."""
    prefix = "≥ " if residual.size_is_partial else ""
    return prefix + format_size(residual.size)


class ResidualList(FilteredColumnView):
    """Residual-config packages with their conffile count and size."""

    def __init__(self) -> None:
        super().__init__(ResidualItem, self._accepts)
        self._terms: tuple[str, ...] = ()
        self.add_text_column(
            _("Package"),
            lambda item: item.residual.name,
            lambda item: item.residual.name,
            expand=True,
        )
        self.add_text_column(
            _("Conffiles"),
            lambda item: str(len(item.residual.conffiles)),
            lambda item: (len(item.residual.conffiles), item.residual.name),
            numeric=True,
        )
        size_column = self.add_text_column(
            _("Size"),
            lambda item: residual_size_text(item.residual),
            lambda item: (item.residual.size, item.residual.name),
            numeric=True,
        )
        self.sort_by(size_column, descending=True)

    def set_residuals(self, residuals: list[ResidualPackage]) -> None:
        """Replace the listed residual packages."""
        self.set_items(ResidualItem(residual) for residual in residuals)

    def set_terms(self, terms: tuple[str, ...]) -> None:
        """Show only packages whose name contains every search term."""
        self._terms = terms
        self.refilter()

    def _accepts(self, item: ResidualItem) -> bool:
        return residual_matches(item.residual, self._terms)
