"""Squarified treemap layout (Bruls, Huizing and van Wijk, 2000).

Rectangles are filled row by row along the shorter side; a row is closed as
soon as adding the next box would make the worst aspect ratio worse. That keeps
blocks close to square, which is what makes labels readable.
"""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Rect:
    """An axis-aligned rectangle in canvas coordinates."""

    x: float
    y: float
    width: float
    height: float

    @property
    def area(self) -> float:
        return self.width * self.height

    def contains(self, x: float, y: float) -> bool:
        return self.x <= x < self.x + self.width and self.y <= y < self.y + self.height

    def inset(self, amount: float) -> "Rect":
        return Rect(
            self.x + amount,
            self.y + amount,
            max(self.width - 2 * amount, 0.0),
            max(self.height - 2 * amount, 0.0),
        )


def squarify(weights: Sequence[float], bounds: Rect) -> list[Rect]:
    """Split *bounds* into rectangles with areas proportional to *weights*.

    Sort weights in descending order for the best shapes. The result keeps the
    input order; non-positive weights get an empty rectangle.
    """
    rects = [Rect(bounds.x, bounds.y, 0.0, 0.0) for _ in weights]
    total = sum(weight for weight in weights if weight > 0)
    if total <= 0 or bounds.area <= 0:
        return rects
    scale = bounds.area / total
    pending = [(index, weight * scale) for index, weight in enumerate(weights) if weight > 0]

    remaining = bounds
    row: list[tuple[int, float]] = []
    for entry in pending:
        side = min(remaining.width, remaining.height)
        extended = [*row, entry]
        if row and _worst_ratio([area for _, area in extended], side) > _worst_ratio(
            [area for _, area in row], side
        ):
            remaining = _place_row(row, remaining, rects)
            row = []
        row.append(entry)
    _place_row(row, remaining, rects)
    return rects


def _worst_ratio(areas: list[float], side: float) -> float:
    """Worst width/height ratio of a row of *areas* laid along a side of *side*."""
    if side <= 0:
        return float("inf")
    row_total = sum(areas)
    side_squared = side * side
    return max(
        max(
            side_squared * area / (row_total * row_total),
            (row_total * row_total) / (side_squared * area),
        )
        for area in areas
    )


def _place_row(row: list[tuple[int, float]], bounds: Rect, rects: list[Rect]) -> Rect:
    """Write the row's rectangles into *rects* and return the space left over."""
    if not row:
        return bounds
    if bounds.width <= 0 or bounds.height <= 0:
        return Rect(bounds.x, bounds.y, 0.0, 0.0)
    row_total = sum(area for _, area in row)
    if bounds.width >= bounds.height:
        column_width = row_total / bounds.height
        y = bounds.y
        for index, area in row:
            height = area / column_width
            rects[index] = Rect(bounds.x, y, column_width, height)
            y += height
        return Rect(bounds.x + column_width, bounds.y, bounds.width - column_width, bounds.height)
    row_height = row_total / bounds.width
    x = bounds.x
    for index, area in row:
        width = area / row_height
        rects[index] = Rect(x, bounds.y, width, row_height)
        x += width
    return Rect(bounds.x, bounds.y + row_height, bounds.width, bounds.height - row_height)
