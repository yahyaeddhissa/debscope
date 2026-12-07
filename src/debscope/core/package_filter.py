"""Audit categories and text search for package lists (UI-independent)."""

from collections.abc import Mapping
from enum import Enum

from debscope.core.models import OriginKind, PackageInfo, ResidualPackage
from debscope.core.snapshot import SystemSnapshot
from debscope.i18n import _


class AuditFilter(Enum):
    """The quick filters shown above the package list."""

    ALL = "all"
    MANUAL = "manual"
    ORPHANS = "orphans"
    THIRD_PARTY = "third-party"
    RESIDUAL = "residual"


def origin_text(package: PackageInfo) -> str:
    """Human-readable origin; packages without any repository are "Local / Obsolete"."""
    if package.origin_kind is OriginKind.LOCAL:
        return _("Local / Obsolete")
    return package.origin_label


def audit_counts(snapshot: SystemSnapshot) -> Mapping[AuditFilter, int]:
    """Number of entries behind each quick filter."""
    return {
        AuditFilter.ALL: len(snapshot.graph),
        AuditFilter.MANUAL: len(snapshot.manual()),
        AuditFilter.ORPHANS: len(snapshot.orphans()),
        AuditFilter.THIRD_PARTY: len(snapshot.third_party()),
        AuditFilter.RESIDUAL: len(snapshot.residuals),
    }


def audit_members(snapshot: SystemSnapshot, audit: AuditFilter) -> frozenset[str] | None:
    """Installed package names in *audit*, or None when every package qualifies.

    Residual packages are not installed, so RESIDUAL yields an empty set here;
    they are listed separately.
    """
    if audit is AuditFilter.ALL:
        return None
    if audit is AuditFilter.MANUAL:
        return frozenset(snapshot.manual())
    if audit is AuditFilter.ORPHANS:
        return frozenset(snapshot.orphans())
    if audit is AuditFilter.THIRD_PARTY:
        return frozenset(snapshot.third_party())
    return frozenset()


def search_terms(text: str) -> tuple[str, ...]:
    """Split a search string into case-folded words."""
    return tuple(word.casefold() for word in text.split())


def package_matches(package: PackageInfo, terms: tuple[str, ...]) -> bool:
    """True if every term occurs in the name, summary, section or origin."""
    haystack = " ".join(
        (package.name, package.summary, package.section, origin_text(package))
    ).casefold()
    return all(term in haystack for term in terms)


def residual_matches(residual: ResidualPackage, terms: tuple[str, ...]) -> bool:
    """True if every term occurs in the residual package's name."""
    name = residual.name.casefold()
    return all(term in name for term in terms)
