from debscope.cli.commands import format_chain
from debscope.cli.render import table
from debscope.core.models import DependencyChain, DepKind
from debscope.core.units import format_size


def test_format_size_uses_iec_units() -> None:
    assert format_size(0) == "0 B"
    assert format_size(1023) == "1023 B"
    assert format_size(1536) == "1.5 KiB"
    assert format_size(1024**3) == "1.0 GiB"


def test_format_chain_marks_weak_edges() -> None:
    chain = DependencyChain(("gimp", "gimp-data"), (DepKind.RECOMMENDS,))

    assert format_chain(chain) == "gimp →[Recommends] gimp-data"


def test_table_aligns_columns() -> None:
    lines = table(["Name", "Size"], [["a", "1 B"], ["long-name", "10 KiB"]], frozenset({1}))

    assert lines == [
        "Name         Size",
        "---------  ------",
        "a             1 B",
        "long-name  10 KiB",
    ]
