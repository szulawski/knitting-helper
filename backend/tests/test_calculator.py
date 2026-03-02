"""Tests for the pure-math calculator module."""

import pytest
from calculator import (
    cm_to_stitches,
    cm_to_rows,
    adapt_pattern_stitches,
    adapt_pattern_rows,
    calculate_proportional_stitches,
    calculate_new_milestones,
)


# ---------------------------------------------------------------------------
# cm_to_stitches / cm_to_rows
# ---------------------------------------------------------------------------

class TestCmConversions:
    def test_cm_to_stitches_basic(self):
        # 20 sts/10 cm, 15 cm → 30 stitches
        assert cm_to_stitches(15.0, 20.0) == 30

    def test_cm_to_stitches_rounds(self):
        # 17 sts/10 cm, 10 cm → 17
        assert cm_to_stitches(10.0, 17.0) == 17

    def test_cm_to_stitches_zero_cm(self):
        assert cm_to_stitches(0.0, 20.0) == 0

    def test_cm_to_rows_basic(self):
        # 28 rows/10 cm, 20 cm → 56
        assert cm_to_rows(20.0, 28.0) == 56

    def test_cm_to_rows_fractional(self):
        # 22 rows/10 cm, 15 cm → 33
        assert cm_to_rows(15.0, 22.0) == 33


# ---------------------------------------------------------------------------
# adapt_pattern_stitches / adapt_pattern_rows
# ---------------------------------------------------------------------------

class TestAdaptPattern:
    def test_adapt_stitches_same_gauge(self):
        assert adapt_pattern_stitches(100, 20.0, 20.0) == 100

    def test_adapt_stitches_tighter_gauge(self):
        # orig 20 sts/10cm (100 sts = 50cm), my gauge 25 sts/10cm → 125 sts
        assert adapt_pattern_stitches(100, 20.0, 25.0) == 125

    def test_adapt_stitches_looser_gauge(self):
        # orig 20 sts/10cm (100 sts = 50cm), my gauge 15 sts/10cm → 75 sts
        assert adapt_pattern_stitches(100, 20.0, 15.0) == 75

    def test_adapt_stitches_zero_gauge_returns_original(self):
        assert adapt_pattern_stitches(100, 0, 20.0) == 100

    def test_adapt_rows_same_gauge(self):
        assert adapt_pattern_rows(50, 28.0, 28.0) == 50

    def test_adapt_rows_different_gauge(self):
        # 50 rows at 28 rows/10cm = 17.86cm, at 22 rows/10cm → 39 rows
        assert adapt_pattern_rows(50, 28.0, 22.0) == 39

    def test_adapt_rows_zero_gauge_returns_original(self):
        assert adapt_pattern_rows(50, 0, 22.0) == 50


# ---------------------------------------------------------------------------
# calculate_proportional_stitches
# ---------------------------------------------------------------------------

class TestProportionalStitches:
    def test_same_gauge(self):
        assert calculate_proportional_stitches(100, 20.0, 20.0) == 100

    def test_proportional_scaling(self):
        # 100 sts, orig 20, my 25 → round(100 * 25/20) = 125
        assert calculate_proportional_stitches(100, 20.0, 25.0) == 125

    def test_zero_gauge(self):
        assert calculate_proportional_stitches(100, 0, 20.0) == 100


# ---------------------------------------------------------------------------
# calculate_new_milestones (3-step pipeline Step 2)
# ---------------------------------------------------------------------------

class TestCalculateNewMilestones:
    def test_sections_format(self):
        extracted = {
            "original_gauge": {"stitches_per_10cm": 20},
            "sections": [
                {"name": "body", "cast_on_or_start_sts": 100, "end_sts": 80},
                {"name": "sleeve", "cast_on_or_start_sts": 40, "end_sts": 40},
            ],
        }
        result = calculate_new_milestones(extracted, 25.0)

        assert "calculated_gauge" in result
        assert result["calculated_gauge"]["user_stitches_per_10cm"] == 25.0
        assert result["calculated_gauge"]["original_stitches_per_10cm"] == 20

        multiplier = (20 / 25.0) ** 0.7
        body = result["sections"][0]
        assert body["cast_on_or_start_sts"] == round(100 * multiplier)
        assert body["end_sts"] == round(80 * multiplier)
        assert body["original_cast_on_or_start_sts"] == 100

    def test_legacy_milestones_format(self):
        extracted = {
            "original_gauge": {"stitches_per_10cm": 18},
            "milestones": [
                {"label": "cast on", "stitches_on_needle": 90},
            ],
        }
        result = calculate_new_milestones(extracted, 20.0)

        multiplier = (18 / 20.0) ** 0.7
        ms = result["milestones"][0]
        assert ms["stitches_on_needle"] == round(90 * multiplier)
        assert ms["original_stitches"] == 90

    def test_missing_gauge_returns_unchanged(self):
        extracted = {
            "original_gauge": {},
            "sections": [{"name": "body", "cast_on_or_start_sts": 100, "end_sts": 80}],
        }
        result = calculate_new_milestones(extracted, 20.0)
        assert result["sections"][0]["cast_on_or_start_sts"] == 100
        assert result["calculated_gauge"]["multiplier"] == 1.0

    def test_zero_user_gauge_returns_unchanged(self):
        extracted = {
            "original_gauge": {"stitches_per_10cm": 20},
            "sections": [{"name": "body", "cast_on_or_start_sts": 100, "end_sts": 80}],
        }
        result = calculate_new_milestones(extracted, 0)
        assert result["sections"][0]["cast_on_or_start_sts"] == 100

    def test_does_not_mutate_input(self):
        extracted = {
            "original_gauge": {"stitches_per_10cm": 20},
            "sections": [{"name": "body", "cast_on_or_start_sts": 100, "end_sts": 80}],
        }
        calculate_new_milestones(extracted, 25.0)
        assert extracted["sections"][0]["cast_on_or_start_sts"] == 100
