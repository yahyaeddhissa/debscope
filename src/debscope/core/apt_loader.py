from collections.abc import Callable
from os import uname

import apt
import apt_pkg

from debscope.core.autoremove_rules import (
    AutoremoveConfig,
    NameMatcher,
    kernel_uname,
    never_autoremove_matcher,
    protected_kernel_unames,
)
from debscope.core.models import DepKind, PackageInfo
from debscope.core.origins import OriginPolicy
from debscope.i18n import _

ProgressCallback = Callable[[str], None]

# dpkg's own status file appears as a pseudo-repository with archive "now".
DPKG_STATUS_ARCHIVE = "now"


def load_installed_packages(
    policy: OriginPolicy, progress: ProgressCallback | None = None
) -> dict[str, PackageInfo]:
    """Open the APT cache and convert every installed package.

    This is slow, the UI must call it from a worker thread.
    """
    report = progress or (lambda _message: None)
    report(_("Opening APT cache"))
    cache = apt.Cache()
    report(_("Reading installed packages"))
    installed = [(package, version) for package in cache if (version := package.installed)]
    never_autoremove = _never_autoremove_matcher(installed)
    packages: dict[str, PackageInfo] = {}
    for package, version in installed:
        info = _to_package_info(package, version, policy, never_autoremove)
        packages[info.name] = info
    return packages


def read_apt_keep_kinds() -> frozenset[DepKind]:
    """Dependency kinds APT's autoremove honours; only valid once ``apt.Cache()`` exists."""
    kinds = {DepKind.DEPENDS}
    if apt_pkg.config.find_b("APT::AutoRemove::RecommendsImportant", True):
        kinds.add(DepKind.RECOMMENDS)
    if apt_pkg.config.find_b("APT::AutoRemove::SuggestsImportant", True):
        kinds.add(DepKind.SUGGESTS)
    return frozenset(kinds)


def _never_autoremove_matcher(
    installed: list[tuple[apt.Package, apt.package.Version]],
) -> NameMatcher:
    """Read APT's autoremove settings; only valid once ``apt.Cache()`` exists."""
    config = apt_pkg.config
    kernel_count = config.find("APT::NeverAutoRemove::KernelCount", "2")
    settings = AutoremoveConfig(
        never_autoremove=tuple(config.value_list("APT::NeverAutoRemove")),
        versioned_kernel_packages=tuple(config.value_list("APT::VersionedKernelPackages")),
        protect_kernels=config.find_b("APT::Protect-Kernels", True),
        kernel_count=int(kernel_count) if kernel_count.isdigit() else 2,
        booted_release=uname().release,
    )
    kernels = {
        package.shortname: version.version
        for package, version in installed
        if kernel_uname(package.shortname)
    }
    unames = protected_kernel_unames(kernels, settings, apt_pkg.version_compare)
    return never_autoremove_matcher(settings, unames)


def _to_package_info(
    package: apt.Package,
    version: apt.package.Version,
    policy: OriginPolicy,
    never_autoremove: NameMatcher,
) -> PackageInfo:
    origin_names = _repository_origins(version)
    if not origin_names and package.candidate is not None:
        # Archives such as -updates only keep the newest version, so a package
        # with a pending upgrade looks repository-less; its upgrade's origin is
        # the meaningful one.
        origin_names = _repository_origins(package.candidate)
    return PackageInfo(
        name=package.name,
        version=version.version,
        architecture=version.architecture or "",
        section=_normalize_section(version.section),
        summary=version.summary or "",
        installed_size=int(version.installed_size or 0),
        is_auto=bool(package.is_auto_installed),
        is_essential=bool(package.essential),
        # python-apt only exposes "Protected: yes" as the low-level "important"
        # flag, which its type stubs omit.
        is_protected=bool(getattr(package._pkg, "important", False)),
        # APT matches the name without architecture qualifier.
        never_autoremove=never_autoremove(package.shortname),
        priority=version.priority or "",
        origin_kind=policy.classify(origin_names),
        origin_label=origin_names[0] if origin_names else "",
        source_name=version.source_name or "",
        homepage=version.homepage or "",
        hard_dep_groups=_resolve_groups(version, "PreDepends", "Depends"),
        recommends=_flatten(_resolve_groups(version, "Recommends")),
        suggests=_flatten(_resolve_groups(version, "Suggests")),
    )


def _repository_origins(version: apt.package.Version) -> list[str]:
    """Origin fields of the repositories shipping *version*, ignoring dpkg's status file.

    Repositories without an Origin field still count as "somewhere", not local.
    """
    return [
        origin.origin or "(unnamed repository)"
        for origin in version.origins
        if origin.archive != DPKG_STATUS_ARCHIVE
    ]


def _resolve_groups(version: apt.package.Version, *dep_types: str) -> tuple[tuple[str, ...], ...]:
    """Resolve each dependency (OR group) to the installed packages satisfying it.

    ``installed_target_versions`` already honours version constraints, OR
    alternatives and virtual packages (Provides). Groups nothing installed
    satisfies, typically uninstalled Recommends, are dropped.
    """
    groups = []
    for dependency in version.get_dependencies(*dep_types):
        targets = dependency.installed_target_versions
        names = dict.fromkeys(target.package.name for target in targets)
        if names:
            groups.append(tuple(names))
    return tuple(groups)


def _flatten(groups: tuple[tuple[str, ...], ...]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(name for group in groups for name in group))


def _normalize_section(section: str | None) -> str:
    """Drop the archive area so ``contrib/utils`` and ``utils`` group together."""
    if not section:
        return "unknown"
    return section.rsplit("/", 1)[-1]
