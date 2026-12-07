"""APT's configured autoremove roots: APT::NeverAutoRemove and kernel protection.

python-apt exposes neither rule, so this mirrors apt-pkg's DefaultRootSetFunc
and KernelAutoRemoveHelper (apt-pkg/algorithms.cc) on plain data. The loader
reads the APT configuration; everything here stays testable without APT.
"""

import functools
import logging
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

log = logging.getLogger(__name__)

KERNEL_IMAGE_PREFIXES = ("linux-image-", "kfreebsd-image-", "gnumach-image-")
MIN_KERNEL_COUNT = 2
_UNAME_START = re.compile(r"[0-9]+\.")

NameMatcher = Callable[[str], bool]
VersionCompare = Callable[[str, str], int]


@dataclass(frozen=True, slots=True)
class AutoremoveConfig:
    """APT settings and system facts that add autoremove roots."""

    never_autoremove: tuple[str, ...] = ()  # APT::NeverAutoRemove regexes
    versioned_kernel_packages: tuple[str, ...] = ()  # APT::VersionedKernelPackages
    protect_kernels: bool = True  # APT::Protect-Kernels
    kernel_count: int = MIN_KERNEL_COUNT  # APT::NeverAutoRemove::KernelCount
    booted_release: str = ""  # uname -r


def kernel_uname(package_name: str) -> str:
    """Return the kernel release named by a kernel image package, or "".

    ``linux-image-6.12.9-amd64`` gives ``6.12.9-amd64``; metapackages such as
    ``linux-image-amd64`` and debug packages give "".
    """
    if package_name.endswith(("-dbg", "-dbgsym")):
        return ""
    for prefix in KERNEL_IMAGE_PREFIXES:
        if package_name.startswith(prefix):
            uname = package_name.removeprefix(prefix)
            if _UNAME_START.match(uname):
                return uname
    return ""


def protected_kernel_unames(
    kernel_versions: Mapping[str, str], config: AutoremoveConfig, compare: VersionCompare
) -> list[str]:
    """Return the kernel releases APT keeps: the booted one plus the newest.

    Args:
        kernel_versions: Installed package names mapped to their versions;
            non-kernel names are ignored.
        config: Kernel protection settings.
        compare: Debian version comparison (``apt_pkg.version_compare``).
    """
    if not config.protect_kernels:
        return []
    unames_by_version: dict[str, list[str]] = {}
    booted_version = ""
    for name, version in kernel_versions.items():
        uname = kernel_uname(name)
        if not uname:
            continue
        unames_by_version.setdefault(version, []).append(uname)
        if uname == config.booted_release:
            booted_version = version
    if not unames_by_version:
        return []

    keep_count = max(config.kernel_count, MIN_KERNEL_COUNT)
    kept = {booted_version} if booted_version else set()
    newest_first = sorted(unames_by_version, key=functools.cmp_to_key(compare), reverse=True)
    for version in newest_first:
        if len(kept) >= keep_count:
            break
        kept.add(version)
    protected = [uname for version in kept for uname in unames_by_version[version]]
    # APT always protects the booted release, even without a matching image package.
    if config.booted_release:
        protected.append(config.booted_release)
    return protected


def never_autoremove_matcher(config: AutoremoveConfig, kernel_unames: Iterable[str]) -> NameMatcher:
    """Build a predicate telling whether APT never autoremoves a package name.

    Like APT, patterns are case-insensitive and match anywhere in the name
    unless anchored. Protected kernels expand every VersionedKernelPackages
    pattern, so ``linux-headers-<uname>`` and friends are kept too.
    """
    patterns = list(config.never_autoremove)
    for uname in kernel_unames:
        for prefix in config.versioned_kernel_packages:
            patterns.append(f"^{prefix}-{re.escape(uname)}$")

    compiled: list[re.Pattern[str]] = []
    for pattern in patterns:
        try:
            compiled.append(re.compile(pattern, re.IGNORECASE))
        except re.error:
            log.warning("Ignoring invalid APT::NeverAutoRemove pattern %r", pattern)

    def matches(name: str) -> bool:
        return any(regex.search(name) for regex in compiled)

    return matches
