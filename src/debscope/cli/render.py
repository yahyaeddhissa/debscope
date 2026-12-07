"""Plain-text and JSON output for CLI commands."""

import json
from collections.abc import Sequence
from dataclasses import dataclass, field


@dataclass(slots=True)
class CommandResult:
    """What a command produced: human-readable lines plus JSON-ready data."""

    lines: list[str] = field(default_factory=list)
    data: object = None


def table(
    columns: Sequence[str],
    rows: Sequence[Sequence[str]],
    right_aligned: frozenset[int] = frozenset(),
) -> list[str]:
    """Format rows as aligned columns; *right_aligned* holds column indexes (e.g. sizes)."""
    widths = [len(title) for title in columns]
    for row in rows:
        widths = [max(width, len(cell)) for width, cell in zip(widths, row, strict=True)]

    def format_row(cells: Sequence[str]) -> str:
        parts = [
            cell.rjust(width) if index in right_aligned else cell.ljust(width)
            for index, (cell, width) in enumerate(zip(cells, widths, strict=True))
        ]
        return "  ".join(parts).rstrip()

    separator = "  ".join("-" * width for width in widths)
    return [format_row(columns), separator, *(format_row(row) for row in rows)]


def emit(result: CommandResult, as_json: bool) -> None:
    """Print a command result to stdout."""
    if as_json:
        print(json.dumps(result.data, indent=2, ensure_ascii=False))
    else:
        print("\n".join(result.lines))
