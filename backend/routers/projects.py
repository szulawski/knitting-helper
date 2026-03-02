from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import database as db

router = APIRouter()


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------

class ProjectCreate(BaseModel):
    project_name: str
    pattern_name: Optional[str] = None
    status: str = "Planowany"
    orig_yarn: Optional[str] = None
    orig_gauge_sts: Optional[float] = None
    orig_gauge_rows: Optional[float] = None
    orig_cast_on: Optional[int] = None
    user_yarn_id: Optional[int] = None
    user_gauge_sts: Optional[float] = None
    user_gauge_rows: Optional[float] = None
    target_width_cm: Optional[float] = None
    target_length_cm: Optional[float] = None
    calc_cast_on: Optional[int] = None
    calc_rows: Optional[int] = None
    original_text: Optional[str] = None
    required_yarn_g: Optional[int] = None
    user_needle_mm: Optional[float] = None
    orig_needle_mm: Optional[float] = None
    selected_size_index: Optional[int] = None
    selected_size_label: Optional[str] = None
    all_heights_cm: Optional[str] = None
    all_total_lengths_cm: Optional[str] = None
    garment_type: Optional[str] = None
    orig_yarn_m_per_100g: Optional[float] = None


class ProjectStatusUpdate(BaseModel):
    status: str


class ProjectInstructionUpdate(BaseModel):
    generated_instruction: str


class ProjectUpdate(BaseModel):
    project_name: Optional[str] = None
    pattern_name: Optional[str] = None
    status: Optional[str] = None
    orig_yarn: Optional[str] = None
    orig_gauge_sts: Optional[float] = None
    orig_gauge_rows: Optional[float] = None
    orig_cast_on: Optional[int] = None
    user_yarn_id: Optional[int] = None
    user_gauge_sts: Optional[float] = None
    user_gauge_rows: Optional[float] = None
    target_width_cm: Optional[float] = None
    target_length_cm: Optional[float] = None
    calc_cast_on: Optional[int] = None
    calc_rows: Optional[int] = None
    original_text: Optional[str] = None
    required_yarn_g: Optional[int] = None
    user_needle_mm: Optional[float] = None
    orig_needle_mm: Optional[float] = None
    selected_size_index: Optional[int] = None
    selected_size_label: Optional[str] = None
    all_heights_cm: Optional[str] = None
    all_total_lengths_cm: Optional[str] = None
    garment_type: Optional[str] = None
    orig_yarn_m_per_100g: Optional[float] = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/")
def list_projects():
    return db.get_all_projects()


@router.get("/{project_id}")
def get_project(project_id: int):
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("/", status_code=201)
def create_project(body: ProjectCreate):
    data = body.model_dump()
    # Auto-populate orig yarn meterage if not provided
    if not data.get("orig_yarn_m_per_100g") and data.get("orig_yarn"):
        m = db.lookup_yarn_meterage(data["orig_yarn"])
        if m > 0:
            data["orig_yarn_m_per_100g"] = m
    new_id = db.add_project(data)
    return {"id": new_id}


@router.patch("/{project_id}")
def patch_project(project_id: int, body: ProjectUpdate):
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    fields = {k: v for k, v in body.model_dump().items() if v is not None}
    db.update_project(project_id, fields)
    return db.get_project_by_id(project_id)


@router.patch("/{project_id}/instruction")
def save_instruction(project_id: int, body: ProjectInstructionUpdate):
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.update_project(project_id, {"generated_instruction": body.generated_instruction})
    return {"ok": True}


@router.delete("/{project_id}", status_code=204)
def remove_project(project_id: int):
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete_project(project_id)


@router.get("/{project_id}/yarn-check")
def yarn_check(project_id: int):
    """Check if the user has enough yarn in stash for this project."""
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    result = db.get_yarn_check(project_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return result
