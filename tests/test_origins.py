from pathlib import Path

from debscope.core.models import OriginKind
from debscope.core.origins import OriginPolicy, load_origin_policy


def test_classify_is_case_insensitive() -> None:
    policy = OriginPolicy.from_names(["Debian"])

    assert policy.classify(["debian"]) is OriginKind.OFFICIAL
    assert policy.classify(["LP-PPA-someone"]) is OriginKind.THIRD_PARTY
    assert policy.classify([]) is OriginKind.LOCAL


def test_any_official_origin_wins() -> None:
    policy = OriginPolicy.from_names(["Debian"])

    assert policy.classify(["packages.example.com", "Debian"]) is OriginKind.OFFICIAL


def test_later_files_replace_or_extend(tmp_path: Path) -> None:
    system = tmp_path / "system.toml"
    system.write_text('official = ["Foo"]\n')
    user = tmp_path / "user.toml"
    user.write_text('extra_official = ["Bar"]\n')

    policy = load_origin_policy([system, user])

    assert policy.official == frozenset({"foo", "bar"})


def test_invalid_or_missing_files_fall_back_to_defaults(tmp_path: Path) -> None:
    broken = tmp_path / "broken.toml"
    broken.write_text("official = [")

    policy = load_origin_policy([broken, tmp_path / "missing.toml"])

    assert "debian" in policy.official
