"""Classify package origins as official, third-party or local."""

import logging
import os
import tomllib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TypeGuard

from debscope.core.models import OriginKind

log = logging.getLogger(__name__)

SYSTEM_CONFIG = Path("/etc/debscope/origins.toml")

# Used when no config file exists; mirrors data/origins.toml.
DEFAULT_OFFICIAL_ORIGINS: tuple[str, ...] = (
    "Debian",
    "Debian Backports",
    "Ubuntu",
    "linuxmint",
    "pop-os-release",
    "pop-os-apps",
    "Raspbian",
    "Raspberry Pi Foundation",
    "Devuan",
    "Kali",
)


@dataclass(frozen=True, slots=True)
class OriginPolicy:
    """Set of Release "Origin" values considered official (case-insensitive)."""

    official: frozenset[str]

    @classmethod
    def from_names(cls, names: Iterable[str]) -> "OriginPolicy":
        """Build a policy from origin names in any letter case."""
        return cls(frozenset(name.casefold() for name in names))

    def classify(self, origins: Iterable[str]) -> OriginKind:
        """Classify a version from the origins of the repositories providing it.

        Args:
            origins: Origin fields of every repository that ships the installed
                version, excluding dpkg's own status file.
        """
        present = [origin for origin in origins if origin]
        if not present:
            return OriginKind.LOCAL
        if any(origin.casefold() in self.official for origin in present):
            return OriginKind.OFFICIAL
        return OriginKind.THIRD_PARTY


def user_config_path() -> Path:
    """Return ``$XDG_CONFIG_HOME/debscope/origins.toml``."""
    config_home = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(config_home) / "debscope" / "origins.toml"


def load_origin_names(paths: Sequence[Path] | None = None) -> list[str]:
    """Load the official origin names, letting later config files override earlier ones.

    Each file may set ``official`` (replaces the list) and/or
    ``extra_official`` (extends it). Unreadable or invalid files are skipped
    with a warning so a typo never prevents the app from starting.
    """
    names = list(DEFAULT_OFFICIAL_ORIGINS)
    for path in paths if paths is not None else (SYSTEM_CONFIG, user_config_path()):
        config = _read_toml(path)
        official = config.get("official")
        if _is_string_list(official):
            names = list(official)
        extra = config.get("extra_official")
        if _is_string_list(extra):
            names += extra
    return names


def load_origin_policy(
    paths: Sequence[Path] | None = None, extra: Iterable[str] = ()
) -> OriginPolicy:
    """Policy from the config files plus *extra* names (from settings.ini)."""
    return OriginPolicy.from_names([*load_origin_names(paths), *extra])


def _read_toml(path: Path) -> dict[str, object]:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError:
        return {}
    except (OSError, tomllib.TOMLDecodeError) as error:
        log.warning("Ignoring origins config %s: %s", path, error)
        return {}


def _is_string_list(value: object) -> TypeGuard[list[str]]:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)
