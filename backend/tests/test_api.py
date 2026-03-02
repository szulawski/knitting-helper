"""Tests for the FastAPI endpoints (no LLM calls — only deterministic routes)."""

import pytest
from fastapi.testclient import TestClient

# Redirect DB to temp file before importing app
import database as db


@pytest.fixture(autouse=True)
def _use_temp_db(tmp_path, monkeypatch):
    test_db = str(tmp_path / "test.db")
    monkeypatch.setattr(db, "DB_NAME", test_db)
    db.init_db()
    yield


@pytest.fixture()
def client():
    from main import app
    return TestClient(app)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# Calculator endpoints
# ---------------------------------------------------------------------------

class TestCalculatorAPI:
    def test_stitches(self, client):
        r = client.post("/api/calculator/stitches", json={"cm": 10, "gauge": 20})
        assert r.status_code == 200
        assert r.json()["stitches"] == 20

    def test_rows(self, client):
        r = client.post("/api/calculator/rows", json={"cm": 20, "gauge": 28})
        assert r.status_code == 200
        assert r.json()["rows"] == 56

    def test_adapt_with_target_width(self, client):
        r = client.post("/api/calculator/adapt", json={
            "orig_stitches": 100,
            "orig_gauge": 20,
            "my_gauge": 22,
            "target_width_cm": 50,
        })
        assert r.status_code == 200
        data = r.json()
        assert data["new_stitches"] == 110  # 50cm × 22/10

    def test_adapt_proportional(self, client):
        r = client.post("/api/calculator/adapt", json={
            "orig_stitches": 100,
            "orig_gauge": 20,
            "my_gauge": 25,
            "use_proportional": True,
        })
        assert r.status_code == 200
        assert r.json()["new_stitches"] == 125

    def test_adapt_missing_gauge_422(self, client):
        r = client.post("/api/calculator/adapt", json={
            "orig_stitches": 100,
            "orig_gauge": 20,
            "my_gauge": 0,
        })
        assert r.status_code == 422


# ---------------------------------------------------------------------------
# Yarn endpoints
# ---------------------------------------------------------------------------

class TestYarnsAPI:
    def _add_yarn(self, client):
        return client.post("/api/yarns/", json={
            "name": "Alpaca",
            "brand": "DROPS",
            "weight_category": "DK",
            "weight_g": 50,
            "length_m": 167,
            "suggested_needles": "3.5mm",
            "gauge_stitches": 24,
            "gauge_rows": 32,
        })

    def test_add_and_list(self, client):
        r = self._add_yarn(client)
        assert r.status_code == 201

        r = client.get("/api/yarns/")
        assert r.status_code == 200
        assert len(r.json()) >= 1

    def test_brands(self, client):
        self._add_yarn(client)
        r = client.get("/api/yarns/brands")
        assert r.status_code == 200
        assert "DROPS" in r.json()


# ---------------------------------------------------------------------------
# Stash endpoints
# ---------------------------------------------------------------------------

class TestStashAPI:
    def test_crud(self, client):
        # Add yarn first
        client.post("/api/yarns/", json={
            "name": "Merino", "brand": "Test", "weight_category": "DK",
            "weight_g": 50, "length_m": 120,
            "suggested_needles": "4mm", "gauge_stitches": 22, "gauge_rows": 30,
        })
        yarns = client.get("/api/yarns/").json()
        yarn_id = yarns[0]["id"]

        # Add to stash
        r = client.post("/api/stash/", json={
            "yarn_id": yarn_id, "colorway": "Blue", "dye_lot": "", "skeins": 5,
        })
        assert r.status_code == 201

        # List
        stash = client.get("/api/stash/").json()
        assert len(stash) == 1
        assert stash[0]["skeins"] == 5.0
        stash_id = stash[0]["id"]

        # Update
        r = client.put(f"/api/stash/{stash_id}", json={
            "colorway": "Red", "dye_lot": "L1", "skeins": 10,
        })
        assert r.status_code == 200

        # Delete
        r = client.delete(f"/api/stash/{stash_id}")
        assert r.status_code == 204
        assert len(client.get("/api/stash/").json()) == 0


# ---------------------------------------------------------------------------
# Needle endpoints
# ---------------------------------------------------------------------------

class TestNeedlesAPI:
    def test_crud(self, client):
        r = client.post("/api/needles/", json={
            "size_mm": 4.0, "brand": "Addi", "cable_type": "Fixed", "cable_length_cm": 80,
        })
        assert r.status_code == 201

        needles = client.get("/api/needles/").json()
        assert len(needles) == 1
        nid = needles[0]["id"]

        r = client.put(f"/api/needles/{nid}", json={
            "size_mm": 5.0, "brand": "Addi", "cable_type": "Fixed", "cable_length_cm": 100,
        })
        assert r.status_code == 200

        r = client.delete(f"/api/needles/{nid}")
        assert r.status_code == 204


# ---------------------------------------------------------------------------
# Cable endpoints
# ---------------------------------------------------------------------------

class TestCablesAPI:
    def test_crud(self, client):
        r = client.post("/api/cables/", json={
            "length_cm": 60, "brand": "ChiaoGoo", "compatible_brand": "ChiaoGoo",
        })
        assert r.status_code == 201

        cables = client.get("/api/cables/").json()
        assert len(cables) == 1
        cid = cables[0]["id"]

        r = client.delete(f"/api/cables/{cid}")
        assert r.status_code == 204


# ---------------------------------------------------------------------------
# Project endpoints (basic CRUD, no AI)
# ---------------------------------------------------------------------------

class TestProjectsAPI:
    def _setup_yarn(self, client) -> int:
        client.post("/api/yarns/", json={
            "name": "Alaska", "brand": "DROPS", "weight_category": "Aran",
            "weight_g": 50, "length_m": 70,
            "suggested_needles": "5mm", "gauge_stitches": 17, "gauge_rows": 22,
        })
        return client.get("/api/yarns/").json()[0]["id"]

    def test_create_and_get(self, client):
        yarn_id = self._setup_yarn(client)
        r = client.post("/api/projects/", json={
            "project_name": "My Sweater",
            "pattern_name": "Test Pattern",
            "status": "Planowany",
            "orig_yarn": "DROPS Alaska",
            "orig_gauge_sts": 17,
            "orig_gauge_rows": 22,
            "orig_cast_on": 82,
            "user_yarn_id": yarn_id,
            "user_gauge_sts": 17,
            "user_gauge_rows": 22,
            "target_width_cm": 0,
            "target_length_cm": 0,
            "calc_cast_on": 82,
            "calc_rows": 0,
            "required_yarn_g": 900,
            "garment_type": "sweater",
        })
        assert r.status_code == 201
        pid = r.json()["id"]

        proj = client.get(f"/api/projects/{pid}").json()
        assert proj["project_name"] == "My Sweater"
        assert proj["garment_type"] == "sweater"

    def test_delete(self, client):
        yarn_id = self._setup_yarn(client)
        r = client.post("/api/projects/", json={
            "project_name": "Delete Me",
            "pattern_name": "X",
            "status": "Planowany",
            "orig_yarn": "",
            "orig_gauge_sts": 0,
            "orig_gauge_rows": 0,
            "orig_cast_on": 0,
            "user_yarn_id": yarn_id,
            "user_gauge_sts": 0,
            "user_gauge_rows": 0,
            "target_width_cm": 0,
            "target_length_cm": 0,
            "calc_cast_on": 0,
            "calc_rows": 0,
            "required_yarn_g": 0,
            "garment_type": "other",
        })
        pid = r.json()["id"]
        r = client.delete(f"/api/projects/{pid}")
        assert r.status_code == 204
