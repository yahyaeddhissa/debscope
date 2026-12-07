"""User preferences stored in ``$XDG_CONFIG_HOME/debscope/settings.ini``.

Shared by the GUI and debscope-cli so both report the same analysis. Unknown
or invalid values fall back to defaults, so a hand-edited typo never prevents
the app from starting.
"""

import configparser
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass, fields
from enum import Enum
from pathlib import Path
from typing import TypeVar

from debscope.core.models import DepKind

log = logging.getLogger(__name__)

T = TypeVar("T")

FOLLOW_APT = "apt"
BOOLEAN_TEXT = {True: "yes", False: "no"}

# Changing any of these changes the analysis, so the snapshot must be rebuilt.
ANALYSIS_FIELDS = frozenset({"keep_recommends", "keep_suggests", "extra_origins"})


class ColorScheme(Enum):
    """Window style preference."""

    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"


@dataclass(frozen=True, slots=True)
class Settings:
    """All user preferences; ``None`` for a keep flag means "use APT's setting"."""

    color_scheme: ColorScheme = ColorScheme.SYSTEM
    keep_recommends: bool | None = None
    keep_suggests: bool | None = None
    extra_origins: tuple[str, ...] = ()
    window_width: int = 1240
    window_height: int = 780
    window_maximized: bool = False
    show_inspector: bool = True


def settings_path() -> Path:
    """Return ``$XDG_CONFIG_HOME/debscope/settings.ini``."""
    config_home = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(config_home) / "debscope" / "settings.ini"


def effective_keep_kinds(
    settings: Settings, apt_keep_kinds: frozenset[DepKind]
) -> frozenset[DepKind]:
    """Dependency kinds that keep packages installed, after user overrides."""
    kinds = {DepKind.DEPENDS}
    for kind, override in (
        (DepKind.RECOMMENDS, settings.keep_recommends),
        (DepKind.SUGGESTS, settings.keep_suggests),
    ):
        keep = kind in apt_keep_kinds if override is None else override
        if keep:
            kinds.add(kind)
    return frozenset(kinds)


def load_settings(path: Path | None = None) -> Settings:
    """Read settings, using defaults for anything missing or invalid."""
    parser = configparser.ConfigParser(interpolation=None)
    source = path or settings_path()
    try:
        with source.open(encoding="utf-8") as handle:
            parser.read_file(handle)
    except FileNotFoundError:
        return Settings()
    except (OSError, UnicodeDecodeError, configparser.Error) as error:
        log.warning("Ignoring settings file %s: %s", source, error)
        return Settings()

    defaults = Settings()

    def get(section: str, key: str, convert: Callable[[str], T], default: T) -> T:
        raw = parser.get(section, key, fallback=None)
        if raw is None:
            return default
        try:
            return convert(raw)
        except ValueError:
            log.warning("Ignoring invalid setting %s.%s = %r", section, key, raw)
            return default

    return Settings(
        color_scheme=get("appearance", "color-scheme", ColorScheme, defaults.color_scheme),
        keep_recommends=get("analysis", "keep-recommends", _parse_override, None),
        keep_suggests=get("analysis", "keep-suggests", _parse_override, None),
        extra_origins=get("analysis", "extra-origins", _parse_lines, ()),
        window_width=get("window", "width", _parse_size, defaults.window_width),
        window_height=get("window", "height", _parse_size, defaults.window_height),
        window_maximized=get("window", "maximized", _parse_bool, False),
        show_inspector=get("window", "show-inspector", _parse_bool, True),
    )


def save_settings(settings: Settings, path: Path | None = None) -> None:
    """Write settings atomically so a crash never leaves a truncated file."""
    parser = configparser.ConfigParser(interpolation=None)
    parser["appearance"] = {"color-scheme": settings.color_scheme.value}
    parser["analysis"] = {
        "keep-recommends": _format_override(settings.keep_recommends),
        "keep-suggests": _format_override(settings.keep_suggests),
        "extra-origins": "\n".join(settings.extra_origins),
    }
    parser["window"] = {
        "width": str(settings.window_width),
        "height": str(settings.window_height),
        "maximized": BOOLEAN_TEXT[settings.window_maximized],
        "show-inspector": BOOLEAN_TEXT[settings.show_inspector],
    }
    target = path or settings_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        parser.write(handle)
    os.replace(temporary, target)


def changed_fields(old: Settings, new: Settings) -> frozenset[str]:
    """Names of the settings that differ between *old* and *new*."""
    return frozenset(
        field.name
        for field in fields(Settings)
        if getattr(old, field.name) != getattr(new, field.name)
    )


def _parse_bool(text: str) -> bool:
    for value, spelling in BOOLEAN_TEXT.items():
        if text.strip().lower() == spelling:
            return value
    raise ValueError(text)


def _parse_override(text: str) -> bool | None:
    return None if text.strip().lower() == FOLLOW_APT else _parse_bool(text)


def _format_override(value: bool | None) -> str:
    return FOLLOW_APT if value is None else BOOLEAN_TEXT[value]


def _parse_lines(text: str) -> tuple[str, ...]:
    return tuple(line.strip() for line in text.splitlines() if line.strip())


def _parse_size(text: str) -> int:
    size = int(text)
    if size <= 0:
        raise ValueError(text)
    return size
