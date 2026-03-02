from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import database as db

router = APIRouter()


class YarnCreate(BaseModel):
    name: str
    brand: Optional[str] = None
    weight_category: Optional[str] = None
    weight_g: Optional[int] = None
    length_m: Optional[int] = None
    suggested_needles: Optional[str] = None
    gauge_stitches: Optional[float] = None
    gauge_rows: Optional[float] = None


@router.get("/brands")
def list_brands():
    return db.get_yarn_brands()


@router.get("/")
def list_yarns(brand: str | None = None):
    return db.get_all_yarns(brand=brand)


@router.post("/", status_code=201)
def add_yarn(body: YarnCreate):
    new_id = db.add_yarn(body.model_dump())
    return {"id": new_id}
