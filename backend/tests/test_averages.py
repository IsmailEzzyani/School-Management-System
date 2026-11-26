"""Rule B — semester average with coefficients; year average with weights."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

import pytest

from app.services.grades_service import (
    is_passed,
    semester_average,
    validate_weights_sum_to_one,
    year_average,
)


@dataclass
class G:
    subject_id: int
    score: float


def test_semester_average_with_coefficients():
    # subject 1 coef 2 score 10; subject 2 coef 1 score 20
    # = (10*2 + 20*1) / (2 + 1) = 40/3 = 13.33
    grades = [G(1, 10), G(2, 20)]
    coefs = {1: 2, 2: 1}
    assert semester_average(grades, coefs) == Decimal("13.33")


def test_semester_average_missing_coefficient_defaults_to_one():
    grades = [G(1, 10), G(2, 20)]
    assert semester_average(grades, {}) == Decimal("15.00")


def test_semester_average_no_grades_returns_none():
    assert semester_average([], {}) is None


def test_year_average_non_equal_weights():
    # s1=10 s2=20 weights 0.4/0.6 -> 4 + 12 = 16
    assert year_average(10, 20, Decimal("0.4"), Decimal("0.6")) == Decimal("16.00")
    # weights 0.5/0.5 -> 15
    assert year_average(10, 20, Decimal("0.5"), Decimal("0.5")) == Decimal("15.00")


def test_year_average_requires_both_semesters():
    assert year_average(None, 20, Decimal("0.4"), Decimal("0.6")) is None
    assert year_average(10, None, Decimal("0.4"), Decimal("0.6")) is None


def test_weights_must_sum_to_one():
    validate_weights_sum_to_one(Decimal("0.4"), Decimal("0.6"))
    validate_weights_sum_to_one(Decimal("0.25"), Decimal("0.75"))
    with pytest.raises(ValueError):
        validate_weights_sum_to_one(Decimal("0.4"), Decimal("0.5"))
    with pytest.raises(ValueError):
        validate_weights_sum_to_one(Decimal("0.6"), Decimal("0.6"))


def test_passing_mark_configurable():
    assert is_passed(Decimal("10.0"), Decimal("10.0")) is True
    assert is_passed(Decimal("9.99"), Decimal("10.0")) is False
    assert is_passed(Decimal("10.0"), Decimal("12.0")) is False  # passing_mark 12
    assert is_passed(Decimal("12.0"), Decimal("12.0")) is True
