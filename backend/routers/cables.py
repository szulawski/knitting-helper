from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import database as db

router = APIRouter()


class CableCreate(BaseModel):
    length_cm: int
    brand: Optional[str] = None
    compatible_brand: Optional[str] = None


@router.get("/")
def list_cables():
    return db.get_all_cables()


@router.post("/", status_code=201)
def add_cable(body: CableCreate):
    new_id = db.add_cable(body.model_dump())
    return {"id": new_id}


@router.delete("/{cable_id}", status_code=204)
def remove_cable(cable_id: int):
    db.delete_cable(cable_id)
