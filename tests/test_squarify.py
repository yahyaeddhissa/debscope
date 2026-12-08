import pytest

from debscope.core.squarify import Rect, squarify

BOUNDS = Rect(0.0, 0.0, 600.0, 400.0)


def test_areas_are_proportional_to_weights() -> None:
    weights = [6.0, 6.0, 4.0, 3.0, 2.0, 2.0, 1.0]

    rects = squarify(weights, BOUNDS)

    total = sum(weights)
    for weight, rect in zip(weights, rects, strict=True):
        assert rect.area == pytest.approx(BOUNDS.area * weight / total)


def test_rectangles_fill_bounds_without_overlap() -> None:
    rects = squarify([5.0, 3.0, 3.0, 2.0, 1.0], BOUNDS)

    assert sum(rect.area for rect in rects) == pytest.approx(BOUNDS.area)
    for rect in rects:
        assert rect.x >= BOUNDS.x - 1e-9
        assert rect.y >= BOUNDS.y - 1e-9
        assert rect.x + rect.width <= BOUNDS.x + BOUNDS.width + 1e-9
        assert rect.y + rect.height <= BOUNDS.y + BOUNDS.height + 1e-9
    for index, first in enumerate(rects):
        for second in rects[index + 1 :]:
            overlap_x = min(first.x + first.width, second.x + second.width) - max(first.x, second.x)
            overlap_y = min(first.y + first.height, second.y + second.height) - max(
                first.y, second.y
            )
            assert overlap_x <= 1e-9 or overlap_y <= 1e-9


def test_equal_weights_stay_nearly_square() -> None:
    rects = squarify([1.0] * 9, Rect(0.0, 0.0, 300.0, 300.0))

    for rect in rects:
        ratio = max(rect.width / rect.height, rect.height / rect.width)
        assert ratio <= 2.0


def test_non_positive_weights_get_empty_rectangles() -> None:
    rects = squarify([0.0, 5.0, -1.0], BOUNDS)

    assert rects[0].area == 0.0
    assert rects[1].area == pytest.approx(BOUNDS.area)
    assert rects[2].area == 0.0


def test_empty_input_gives_empty_result() -> None:
    assert squarify([], BOUNDS) == []
