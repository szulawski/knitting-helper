"""Pure maths helpers for stitch / row calculations."""

import copy


def cm_to_stitches(cm: float, gauge_sts_per_10cm: float) -> int:
    """Convert centimetres to stitch count based on gauge."""
    return round(cm * gauge_sts_per_10cm / 10)


def cm_to_rows(cm: float, gauge_rows_per_10cm: float) -> int:
    """Convert centimetres to row count based on gauge."""
    return round(cm * gauge_rows_per_10cm / 10)


def adapt_pattern_stitches(
    original_stitches: int,
    original_gauge: float,
    my_gauge: float,
) -> int:
    """Adapt a stitch count from the pattern gauge to the user's gauge."""
    if original_gauge == 0:
        return original_stitches
    original_width_cm = original_stitches / original_gauge * 10
    return cm_to_stitches(original_width_cm, my_gauge)


def adapt_pattern_rows(
    original_rows: int,
    original_row_gauge: float,
    my_row_gauge: float,
) -> int:
    """Adapt a row count from the pattern gauge to the user's gauge."""
    if original_row_gauge == 0:
        return original_rows
    original_length_cm = original_rows / original_row_gauge * 10
    return cm_to_rows(original_length_cm, my_row_gauge)


def calculate_proportional_stitches(
    original_stitches: int,
    original_gauge: float,
    my_gauge: float,
) -> int:
    """
    Scale stitch count directly by the gauge ratio.

    Useful for cable patterns where the physical width should scale
    proportionally rather than targeting a fixed centimetre measurement.
    """
    if original_gauge == 0:
        return original_stitches
    return round(original_stitches * my_gauge / original_gauge)


# ---------------------------------------------------------------------------
# 3-Step Pipeline: Step 2 — pure math milestone recalculation
# ---------------------------------------------------------------------------

def calculate_new_milestones(extracted_json: dict, user_gauge_sts: float) -> dict:
    """
    STEP 2 of the 3-step pipeline.

    Takes the LLM-extracted JSON (with original sections) and the user's
    gauge, then recalculates every stitch count using a power-0.7 multiplier.

    Formula:  multiplier = (original_gauge_sts / user_gauge_sts) ** 0.7
              new_stitches = round(original_stitches * multiplier)

    The power-0.7 compensates for the non-linear relationship between gauge
    and needle size changes (empirically validated for knitting).

    Handles both new 'sections' format and legacy 'milestones' format.

    Returns a deep copy of the input dict with updated stitch counts and
    an added 'calculated_gauge' section.
    """
    result = copy.deepcopy(extracted_json)

    orig_gauge_sts = (
        result.get("original_gauge", {}).get("stitches_per_10cm", 0)
    )
    if not orig_gauge_sts or not user_gauge_sts:
        # Cannot calculate without gauge — return as-is
        result["calculated_gauge"] = {
            "user_stitches_per_10cm": user_gauge_sts,
            "multiplier": 1.0,
            "note": "Missing gauge data — sections unchanged",
        }
        return result

    multiplier = (orig_gauge_sts / user_gauge_sts) ** 0.7

    result["calculated_gauge"] = {
        "user_stitches_per_10cm": user_gauge_sts,
        "original_stitches_per_10cm": orig_gauge_sts,
        "multiplier": round(multiplier, 4),
    }

    # New format: sections with cast_on_or_start_sts / end_sts
    for section in result.get("sections", []):
        for field in ("cast_on_or_start_sts", "end_sts"):
            original_sts = section.get(field, 0)
            if original_sts:
                section[f"original_{field}"] = original_sts
                section[field] = round(original_sts * multiplier)
        # Also scale any stitch counts mentioned in shaping text
        # (we leave shaping text as-is — Step 3 LLM will use the
        #  start/end stitch counts which are already recalculated)

    # Legacy format: milestones with stitches_on_needle
    for milestone in result.get("milestones", []):
        original_sts = milestone.get("stitches_on_needle", 0)
        if original_sts:
            milestone["original_stitches"] = original_sts
            milestone["stitches_on_needle"] = round(original_sts * multiplier)

    return result
