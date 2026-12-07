"""GObject wrappers so core dataclasses can live in Gio.ListStore models."""

from gi.repository import GObject

from debscope.core.models import Footprint, PackageInfo, ResidualPackage


class PackageItem(GObject.Object):
    """An installed package with its precomputed footprint."""

    def __init__(self, package: PackageInfo, footprint: Footprint) -> None:
        super().__init__()
        self.package = package
        self.footprint = footprint


class ResidualItem(GObject.Object):
    """A removed package whose configuration files remain."""

    def __init__(self, residual: ResidualPackage) -> None:
        super().__init__()
        self.residual = residual
