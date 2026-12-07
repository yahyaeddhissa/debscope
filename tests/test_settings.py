from pathlib import Path

from debscope.core.models import DepKind
from debscope.core.origins import load_origin_policy
from debscope.core.settings import (
    ColorScheme,
    Settings,
    changed_fields,
    effective_keep_kinds,
    load_settings,
    save_settings,
)

APT_DEFAULT_KINDS = frozenset(DepKind)


def test_missing_file_gives_defaults(tmp_path: Path) -> None:
    assert load_settings(tmp_path / "missing.ini") == Settings()


def test_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "debscope" / "settings.ini"
    settings = Settings(
        color_scheme=ColorScheme.DARK,
        keep_recommends=False,
        extra_origins=("packages.example.com", "Raspberry Pi Foundation"),
        window_width=900,
        window_maximized=True,
        show_inspector=False,
    )

    save_settings(settings, path)

    assert load_settings(path) == settings
    assert not path.with_name("settings.ini.tmp").exists()


def test_invalid_values_fall_back_individually(tmp_path: Path) -> None:
    path = tmp_path / "settings.ini"
    path.write_text(
        "[appearance]\ncolor-scheme = purple\n"
        "[analysis]\nkeep-suggests = no\nkeep-recommends = maybe\n"
        "[window]\nwidth = -5\nheight = 500\n"
    )

    settings = load_settings(path)

    assert settings.color_scheme is ColorScheme.SYSTEM
    assert settings.keep_suggests is False
    assert settings.keep_recommends is None
    assert (settings.window_width, settings.window_height) == (Settings().window_width, 500)


def test_unparsable_file_gives_defaults(tmp_path: Path) -> None:
    path = tmp_path / "settings.ini"
    path.write_text("no section header\n")

    assert load_settings(path) == Settings()


def test_keep_kinds_follow_apt_unless_overridden() -> None:
    apt_without_suggests = frozenset({DepKind.DEPENDS, DepKind.RECOMMENDS})

    assert effective_keep_kinds(Settings(), apt_without_suggests) == apt_without_suggests
    assert effective_keep_kinds(Settings(keep_suggests=True), apt_without_suggests) == (
        APT_DEFAULT_KINDS
    )
    assert effective_keep_kinds(Settings(keep_recommends=False), APT_DEFAULT_KINDS) == {
        DepKind.DEPENDS,
        DepKind.SUGGESTS,
    }


def test_changed_fields() -> None:
    old = Settings()
    new = Settings(color_scheme=ColorScheme.DARK, extra_origins=("Foo",))

    assert changed_fields(old, new) == {"color_scheme", "extra_origins"}


def test_extra_origins_extend_configured_ones(tmp_path: Path) -> None:
    system = tmp_path / "system.toml"
    system.write_text('official = ["Debian"]\n')

    policy = load_origin_policy([system], extra=["Packages.Example.com"])

    assert policy.official == frozenset({"debian", "packages.example.com"})
