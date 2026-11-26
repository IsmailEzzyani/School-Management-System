"""Grade/average computation — pure functions over domain objects.

Semester average = Σ(score × coefficient) / Σ(coefficient) over grades recorded
for that semester. Year average = s1 × weight_s1 + s2 × weight_s2 (weights from
the AcademicYear; defaults 0.4 / 0.6; validated to sum to 1).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from decimal import Decimal, ROUND_HALF_UP

TWO_PLACES = Decimal("0.01")


def _dec(value: float | int | Decimal | str) -> Decimal:
    return Decimal(str(value))


def q2(value: Decimal) -> Decimal:
    """Quantize to 2 decimal places."""
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def semester_average(
    grades: Iterable,
    coefficients: Mapping[int, float | int | Decimal],
) -> Decimal | None:
    """Weighted average for one semester.

    `grades`: objects with `.subject_id` and `.score`.
    `coefficients`: subject_id -> coefficient (defaults to 1 when missing).
    Returns None when there are no grades (or total coefficient is zero).
    """
    total = Decimal("0")
    total_coef = Decimal("0")
    for g in grades:
        coef = _dec(coefficients.get(getattr(g, "subject_id"), 1))
        if coef == 0:
            continue
        total += _dec(g.score) * coef
        total_coef += coef
    if total_coef == 0:
        return None
    return q2(total / total_coef)


def year_average(
    s1_average: float | int | Decimal | None,
    s2_average: float | int | Decimal | None,
    weight_s1: float | int | Decimal = Decimal("0.4"),
    weight_s2: float | int | Decimal = Decimal("0.6"),
) -> Decimal | None:
    """Weighted year average. None unless BOTH semesters have a value."""
    if s1_average is None or s2_average is None:
        return None
    return q2(_dec(s1_average) * _dec(weight_s1) + _dec(s2_average) * _dec(weight_s2))


def is_passed(year_average_value: float | int | Decimal, passing_mark: float | int | Decimal) -> bool:
    """passed if year_average >= passing_mark."""
    return _dec(year_average_value) >= _dec(passing_mark)


def validate_weights_sum_to_one(weight_s1: float | int | Decimal, weight_s2: float | int | Decimal) -> None:
    """Raise ValueError unless weights sum to exactly 1."""
    if q2(_dec(weight_s1) + _dec(weight_s2)) != Decimal("1.00"):
        raise ValueError(f"weight_s1 + weight_s2 must equal 1 (got {weight_s1} + {weight_s2})")
