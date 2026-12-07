"""Shared fixtures: a small, hand-made package universe.

    firefox* ──> libgtk3 ──> libglib <── ppa-app* (third-party)
       │            └──> libcairo ──┘
       └──> libnss3
    gimp* ──> libgtk3, libgegl ──> libbabl;  gimp ··Recommends··> gimp-data
    mail-client* ──> exim | postfix
    vim* ──> vim-runtime;  vim ··Suggests··> ctags
    libold ──> libolddep            (orphan subtree)
    cycle-a <──> cycle-b            (unreachable cycle)
    local-tool*                     (local .deb)

``*`` marks manually installed packages; everything else is auto-installed.
"""

from collections.abc import Sequence

import pytest

from debscope.core.graph import PackageGraph
from debscope.core.models import OriginKind, PackageInfo


def make_package(
    name: str,
    size: int,
    *,
    manual: bool = False,
    essential: bool = False,
    protected: bool = False,
    never_autoremove: bool = False,
    depends: Sequence[str | tuple[str, ...]] = (),
    recommends: Sequence[str] = (),
    suggests: Sequence[str] = (),
    origin: OriginKind = OriginKind.OFFICIAL,
) -> PackageInfo:
    """Build a PackageInfo; a tuple in *depends* is an OR group."""
    groups = tuple((group,) if isinstance(group, str) else tuple(group) for group in depends)
    return PackageInfo(
        name=name,
        version="1.0",
        architecture="amd64",
        section="libs",
        summary=f"{name} summary",
        installed_size=size,
        is_auto=not manual,
        is_essential=essential,
        is_protected=protected,
        never_autoremove=never_autoremove,
        priority="optional",
        origin_kind=origin,
        origin_label="" if origin is OriginKind.LOCAL else "Debian",
        hard_dep_groups=groups,
        recommends=tuple(recommends),
        suggests=tuple(suggests),
    )


def sample_packages() -> dict[str, PackageInfo]:
    """The package universe drawn in the module docstring."""
    packages = [
        make_package("firefox", 100, manual=True, depends=["libgtk3", "libnss3"]),
        make_package("libnss3", 10),
        make_package(
            "gimp", 50, manual=True, depends=["libgtk3", "libgegl"], recommends=["gimp-data"]
        ),
        make_package("gimp-data", 30),
        make_package("libgegl", 20, depends=["libbabl"]),
        make_package("libbabl", 5),
        make_package("libgtk3", 40, depends=["libglib", "libcairo"]),
        make_package("libcairo", 6, depends=["libglib"]),
        make_package("libglib", 8),
        make_package("mail-client", 3, manual=True, depends=[("exim", "postfix")]),
        make_package("exim", 4),
        make_package("postfix", 7),
        make_package("vim", 9, manual=True, depends=["vim-runtime"], suggests=["ctags"]),
        make_package("vim-runtime", 11),
        make_package("ctags", 2),
        make_package("libold", 12, depends=["libolddep"]),
        make_package("libolddep", 13),
        make_package("cycle-a", 1, depends=["cycle-b"]),
        make_package("cycle-b", 1, depends=["cycle-a"]),
        make_package("local-tool", 15, manual=True, origin=OriginKind.LOCAL),
        make_package(
            "ppa-app", 16, manual=True, depends=["libglib"], origin=OriginKind.THIRD_PARTY
        ),
    ]
    return {package.name: package for package in packages}


@pytest.fixture
def graph() -> PackageGraph:
    """Graph over the sample universe with APT's default keep kinds."""
    return PackageGraph(sample_packages())


@pytest.fixture
def essential_graph() -> PackageGraph:
    """Auto-installed packages APT still keeps as roots, as minimal images leave them.

    app* ──> libc;  bash(E) ──> libc, libtinfo;  coreutils(E);  login(P);  stale
    linux-image-6.1.0-1-amd64(N)   (E) Essential, (P) Protected, (N) NeverAutoRemove
    """
    packages = [
        make_package("app", 10, manual=True, depends=["libc"]),
        make_package("bash", 7, essential=True, depends=["libc", "libtinfo"]),
        make_package("coreutils", 18, essential=True),
        make_package("login", 2, protected=True),
        make_package("linux-image-6.1.0-1-amd64", 90, never_autoremove=True),
        make_package("libc", 12),
        make_package("libtinfo", 1),
        make_package("stale", 3),
    ]
    return PackageGraph({package.name: package for package in packages})
