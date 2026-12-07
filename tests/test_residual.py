from pathlib import Path

from debscope.core.residual import measure_files, parse_dpkg_query

SAMPLE_OUTPUT = """\
install ok installed\tbash
 /etc/bash.bashrc 89269e1298235f1b12b4c16e4065ad0d
deinstall ok config-files\tfoo
 /etc/foo/foo.conf 0123456789abcdef0123456789abcdef
 /etc/foo/old.conf 0123456789abcdef0123456789abcdef obsolete
 /etc/foo/my dir/x.conf 0123456789abcdef0123456789abcdef
deinstall ok config-files\tbar:i386

install ok installed\tcoreutils
"""


def test_parse_keeps_only_config_files_packages() -> None:
    parsed = parse_dpkg_query(SAMPLE_OUTPUT)

    assert parsed == {
        "foo": ["/etc/foo/foo.conf", "/etc/foo/old.conf", "/etc/foo/my dir/x.conf"],
        "bar:i386": [],
    }


def test_measure_counts_existing_regular_files(tmp_path: Path) -> None:
    config = tmp_path / "a.conf"
    config.write_text("hello")
    folder = tmp_path / "dir"
    folder.mkdir()

    total, partial = measure_files([str(config), str(folder), str(tmp_path / "missing")])

    assert (total, partial) == (5, False)
