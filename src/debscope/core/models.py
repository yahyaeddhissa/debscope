"""Plain data models shared by the engine, the CLI and the UI."""

from dataclasses import dataclass, field
from enum import Enum


class DepKind(Enum):
    """Kind of a dependency edge; a lower value means a stronger dependency."""

    DEPENDS = 0  # Depends and Pre-Depends
    RECOMMENDS = 1
    SUGGESTS = 2


class OriginKind(Enum):
    """Where the installed version of a package came from."""

    OFFICIAL = "official"
    THIRD_PARTY = "third-party"
    LOCAL = "local"  # no repository provides it: local .deb or obsolete


@dataclass(frozen=True, slots=True)
class PackageInfo:
    """Metadata of one installed package.

    Dependencies are already resolved to *installed* package names. An OR group
    such as ``exim4 | postfix`` lists every installed alternative, and virtual
    packages are replaced by their installed providers.
    """

    name: str
    version: str
    architecture: str
    section: str
    summary: str
    installed_size: int  # bytes
    is_auto: bool
    is_essential: bool
    is_protected: bool  # "Protected: yes", e.g. login since trixie
    never_autoremove: bool  # matches APT::NeverAutoRemove or is a protected kernel
    priority: str
    origin_kind: OriginKind
    origin_label: str  # Release "Origin" field, empty for local packages
    source_name: str = ""
    homepage: str = ""
    hard_dep_groups: tuple[tuple[str, ...], ...] = ()
    recommends: tuple[str, ...] = ()
    suggests: tuple[str, ...] = ()

    @property
    def is_manual(self) -> bool:
        """True if the user installed this package explicitly."""
        return not self.is_auto

    @property
    def is_root(self) -> bool:
        """True if APT keeps this package regardless of dependents.

        APT's autoremove marks Essential and Protected packages as roots even
        when they are flagged auto-installed, which minimal images and
        debootstrap often do. It also keeps names matched by its config.
        """
        return self.is_manual or self.is_essential or self.is_protected or self.never_autoremove

    @property
    def is_third_party(self) -> bool:
        """True for non-official packages, including local/obsolete ones."""
        return self.origin_kind is not OriginKind.OFFICIAL

    @property
    def hard_depends(self) -> tuple[str, ...]:
        """All packages named in Depends/Pre-Depends, without duplicates."""
        unique = dict.fromkeys(name for group in self.hard_dep_groups for name in group)
        return tuple(unique)


@dataclass(frozen=True, slots=True)
class DependencyChain:
    """A path from a root package (see ``PackageInfo.is_root``) down to a target package.

    ``kinds[i]`` is the edge from ``packages[i]`` to ``packages[i + 1]``.
    """

    packages: tuple[str, ...]
    kinds: tuple[DepKind, ...]

    @property
    def root(self) -> str:
        """The root (manual, Essential or Protected) package at the top of the chain."""
        return self.packages[0]

    @property
    def target(self) -> str:
        """The package whose presence the chain explains."""
        return self.packages[-1]


@dataclass(frozen=True, slots=True)
class Footprint:
    """Sizes in bytes for one package."""

    direct_size: int
    exclusive_size: int  # package + dependencies nothing else keeps installed
    exclusive_count: int


@dataclass(frozen=True, slots=True)
class CascadeFootprint:
    """What ``apt-get purge --autoremove`` would take away for some targets."""

    removed: tuple[str, ...]  # targets plus dependents that would break
    orphaned: tuple[str, ...]  # auto packages no longer needed afterwards
    total_size: int


@dataclass(frozen=True, slots=True)
class ResidualPackage:
    """A removed package whose configuration files are still on disk."""

    name: str
    conffiles: tuple[str, ...]
    size: int  # bytes of conffiles that still exist
    size_is_partial: bool  # some files could not be inspected (permissions)


@dataclass(slots=True)
class CleanupPlan:
    """Packages staged for purge and the result of the dry run."""

    requested: list[str]
    to_remove: list[str] = field(default_factory=list)
    freed_bytes: int = 0
    essential_hits: list[str] = field(default_factory=list)
    critical_hits: list[str] = field(default_factory=list)

    @property
    def is_dangerous(self) -> bool:
        """True if the plan touches Essential or core desktop packages."""
        return bool(self.essential_hits or self.critical_hits)
