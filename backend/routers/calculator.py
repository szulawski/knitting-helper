from fastapi import APIRouter
from pydantic import BaseModel
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import calculator as calc

router = APIRouter()


class StitchesRequest(BaseModel):
    cm: float
    gauge: float


class RowsRequest(BaseModel):
    cm: float
    gauge: float


from typing import Optional

class AdaptRequest(BaseModel):
    orig_stitches: int = 0
    orig_gauge: float = 0.0
    my_gauge: float = 0.0
    orig_rows: int = 0
    orig_row_gauge: float = 0.0
    my_row_gauge: float = 0.0
    target_width_cm: float = 0.0
    target_length_cm: float = 0.0
    use_proportional: bool = False


@router.post("/stitches")
def stitches(body: StitchesRequest):
    return {"stitches": calc.cm_to_stitches(body.cm, body.gauge)}


@router.post("/rows")
def rows(body: RowsRequest):
    return {"rows": calc.cm_to_rows(body.cm, body.gauge)}


@router.post("/adapt")
def adapt(body: AdaptRequest):
    from fastapi import HTTPException
    if not body.my_gauge:
        raise HTTPException(status_code=422, detail="my_gauge must be greater than 0")

    # Fall back to stitch gauge for rows if row gauge not provided
    my_row_gauge = body.my_row_gauge or body.my_gauge
    orig_row_gauge = body.orig_row_gauge or my_row_gauge

    # Stitch count: if target width provided → use it directly (user specifies desired size)
    # otherwise → scale proportionally from orig_stitches (preserves original proportions)
    if body.target_width_cm:
        new_sts = calc.cm_to_stitches(body.target_width_cm, body.my_gauge)
    elif body.use_proportional:
        new_sts = calc.calculate_proportional_stitches(
            body.orig_stitches, body.orig_gauge, body.my_gauge
        )
    else:
        new_sts = calc.adapt_pattern_stitches(
            body.orig_stitches, body.orig_gauge, body.my_gauge
        )

    new_rows = calc.cm_to_rows(body.target_length_cm, my_row_gauge) if body.target_length_cm else 0

    return {
        "new_stitches": new_sts,
        "new_rows": new_rows,
        "target_width_cm": round(new_sts / body.my_gauge * 10, 1),
        "target_length_cm": body.target_length_cm,
    }
