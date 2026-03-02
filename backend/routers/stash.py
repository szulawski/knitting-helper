from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import database as db

router = APIRouter()


class StashCreate(BaseModel):
    yarn_id: int
    colorway: Optional[str] = None
    dye_lot: Optional[str] = None
    skeins: float = 1.0


class StashUpdate(BaseModel):
    colorway: Optional[str] = None
    dye_lot: Optional[str] = None
    skeins: float


@router.get("/")
def list_stash():
    return db.get_stash_view()


@router.post("/", status_code=201)
def add_stash(body: StashCreate):
    new_id = db.add_to_stash(body.model_dump())
    return {"id": new_id}


@router.put("/{stash_id}")
def update_stash(stash_id: int, body: StashUpdate):
    db.update_stash_entry(stash_id, body.model_dump())
    return {"ok": True}


@router.delete("/{stash_id}", status_code=204)
def remove_stash(stash_id: int):
    db.delete_stash_entry(stash_id)
