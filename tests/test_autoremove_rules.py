import pytest

from debscope.core.autoremove_rules import (
    AutoremoveConfig,
    kernel_uname,
    never_autoremove_matcher,
    protected_kernel_unames,
)

DEBIAN_KERNEL_PATTERNS = ("linux-.*", ".*-modules")


def compare_versions(left: str, right: str) -> int:
    """Stand-in for apt_pkg.version_compare on plain dotted integers."""
    left_parts = [int(part) for part in left.split(".")]
    right_parts = [int(part) for part in right.split(".")]
    return (left_parts > right_parts) - (left_parts < right_parts)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("linux-image-6.12.9-amd64", "6.12.9-amd64"),
        ("linux-image-amd64", ""),
        ("linux-image-6.12.9-amd64-dbg", ""),
        ("linux-image-6.12.9-amd64-unsigned-dbgsym", ""),
        ("kfreebsd-image-10.3-0-amd64", "10.3-0-amd64"),
        ("linux-headers-6.12.9-amd64", ""),
        ("bash", ""),
    ],
)
def test_kernel_uname(name: str, expected: str) -> None:
    assert kernel_uname(name) == expected


def test_booted_and_newest_kernels_are_protected() -> None:
    kernels = {
        "linux-image-6.1.0-1-amd64": "6.1.1",
        "linux-image-6.1.0-2-amd64": "6.1.2",
        "linux-image-6.1.0-3-amd64": "6.1.3",
        "linux-image-6.1.0-4-amd64": "6.1.4",
        "linux-image-amd64": "6.1.4",
    }
    config = AutoremoveConfig(booted_release="6.1.0-1-amd64")

    protected = protected_kernel_unames(kernels, config, compare_versions)

    # Two kernels in total: the booted one plus the newest; the booted
    # release is listed again, as APT does.
    assert sorted(protected) == ["6.1.0-1-amd64", "6.1.0-1-amd64", "6.1.0-4-amd64"]


def test_kernel_count_is_at_least_two() -> None:
    kernels = {f"linux-image-6.1.0-{n}-amd64": f"6.1.{n}" for n in range(1, 5)}
    config = AutoremoveConfig(kernel_count=1)

    protected = protected_kernel_unames(kernels, config, compare_versions)

    assert sorted(protected) == ["6.1.0-3-amd64", "6.1.0-4-amd64"]


def test_kernel_protection_can_be_disabled() -> None:
    kernels = {"linux-image-6.1.0-1-amd64": "6.1.1"}
    config = AutoremoveConfig(protect_kernels=False, booted_release="6.1.0-1-amd64")

    assert protected_kernel_unames(kernels, config, compare_versions) == []


def test_matcher_expands_versioned_kernel_patterns() -> None:
    config = AutoremoveConfig(
        never_autoremove=("^firmware-linux.*", "^Linux-Image-[a-z0-9]*$"),
        versioned_kernel_packages=DEBIAN_KERNEL_PATTERNS,
    )

    matches = never_autoremove_matcher(config, ["6.1.0-4-amd64"])

    assert matches("firmware-linux-free")
    assert matches("linux-image-amd64")  # patterns are case-insensitive
    assert matches("linux-headers-6.1.0-4-amd64")
    assert matches("nvidia-modules-6.1.0-4-amd64")
    assert matches("linux-image-6.1.0-3-amd64") is False
    assert matches("bash") is False


def test_invalid_patterns_are_ignored() -> None:
    config = AutoremoveConfig(never_autoremove=("^broken[", "^kept$"))

    matches = never_autoremove_matcher(config, [])

    assert matches("kept")
    assert matches("broken[") is False
