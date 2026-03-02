from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import database as db

router = APIRouter()


class NeedleCreate(BaseModel):
    size_mm: float
    brand: Optional[str] = None
    cable_type: str = "Brak żyłki"
    cable_length_cm: int = 0


class NeedleUpdate(BaseModel):
    size_mm: float
    brand: Optional[str] = None
    cable_type: str = "Brak żyłki"
    cable_length_cm: int = 0


@router.get("/")
def list_needles():
    return db.get_all_needles()


@router.post("/", status_code=201)
def add_needle(body: NeedleCreate):
    new_id = db.add_needle(body.model_dump())
    return {"id": new_id}


@router.put("/{needle_id}")
def update_needle(needle_id: int, body: NeedleUpdate):
    needle = db.get_all_needles()
    ids = [n["id"] for n in needle]
    if needle_id not in ids:
        raise HTTPException(status_code=404, detail="Needle not found")
    db.update_needle(needle_id, body.model_dump())
    return {"ok": True}


@router.delete("/{needle_id}", status_code=204)
def remove_needle(needle_id: int):
    db.delete_needle(needle_id)
