"""Tests for the database layer using an in-memory SQLite database."""

import sqlite3
import pytest
import database as db


# ---------------------------------------------------------------------------
# Fixtures — override the DB to use a temporary file per test
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _use_temp_db(tmp_path, monkeypatch):
    """Redirect database.DB_NAME to a temp file so tests don't touch prod data."""
    test_db = str(tmp_path / "test.db")
    monkeypatch.setattr(db, "DB_NAME", test_db)
    db.init_db()
    yield


def _add_sample_yarn() -> int:
    return db.add_yarn({
        "name": "Alaska",
        "brand": "DROPS",
        "weight_category": "Aran",
        "weight_g": 50,
        "length_m": 70,
        "suggested_needles": "5mm",
        "gauge_stitches": 17,
        "gauge_rows": 22,
    })


def _add_sample_project(yarn_id: int, **overrides) -> int:
    data = {
        "project_name": "Test Sweater",
        "pattern_name": "Urban Forest",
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
        "original_text": None,
        "required_yarn_g": 900,
        "user_needle_mm": None,
        "orig_needle_mm": 5.0,
        "selected_size_index": 1,
        "selected_size_label": "M",
        "all_heights_cm": "",
        "all_total_lengths_cm": "",
        "garment_type": "sweater",
        "orig_yarn_m_per_100g": 140.0,
    }
    data.update(overrides)
    return db.add_project(data)


# ---------------------------------------------------------------------------
# Yarn tests
# ---------------------------------------------------------------------------

class TestYarns:
    def test_add_and_list_yarns(self):
        yarn_id = _add_sample_yarn()
        yarns = db.get_all_yarns()
        assert len(yarns) == 1
        assert yarns[0]["name"] == "Alaska"
        assert yarns[0]["id"] == yarn_id

    def test_get_yarn_brands(self):
        _add_sample_yarn()
        brands = db.get_yarn_brands()
        assert "DROPS" in brands

    def test_filter_yarns_by_brand(self):
        _add_sample_yarn()
        drops = db.get_all_yarns(brand="DROPS")
        assert len(drops) == 1
        other = db.get_all_yarns(brand="Sandnes")
        assert len(other) == 0


# ---------------------------------------------------------------------------
# Stash tests
# ---------------------------------------------------------------------------

class TestStash:
    def test_add_and_view_stash(self):
        yarn_id = _add_sample_yarn()
        stash_id = db.add_to_stash({
            "yarn_id": yarn_id,
            "colorway": "Forest Green",
            "dye_lot": "A1",
            "skeins": 5.0,
        })
        view = db.get_stash_view()
        assert len(view) == 1
        assert view[0]["skeins"] == 5.0
        assert view[0]["total_meters"] == 350  # 5 × 70

    def test_update_stash(self):
        yarn_id = _add_sample_yarn()
        stash_id = db.add_to_stash({
            "yarn_id": yarn_id,
            "colorway": "Blue",
            "dye_lot": "",
            "skeins": 3.0,
        })
        db.update_stash_entry(stash_id, {"colorway": "Red", "dye_lot": "B2", "skeins": 10.0})
        view = db.get_stash_view()
        assert view[0]["colorway"] == "Red"
        assert view[0]["skeins"] == 10.0

    def test_delete_stash(self):
        yarn_id = _add_sample_yarn()
        stash_id = db.add_to_stash({
            "yarn_id": yarn_id, "colorway": "", "dye_lot": "", "skeins": 1.0,
        })
        db.delete_stash_entry(stash_id)
        assert len(db.get_stash_view()) == 0


# ---------------------------------------------------------------------------
# Project tests
# ---------------------------------------------------------------------------

class TestProjects:
    def test_create_and_get_project(self):
        yarn_id = _add_sample_yarn()
        proj_id = _add_sample_project(yarn_id)
        proj = db.get_project_by_id(proj_id)
        assert proj is not None
        assert proj["project_name"] == "Test Sweater"
        assert proj["garment_type"] == "sweater"
        assert proj["orig_yarn_m_per_100g"] == 140.0

    def test_list_projects(self):
        yarn_id = _add_sample_yarn()
        _add_sample_project(yarn_id)
        projects = db.get_all_projects()
        assert len(projects) == 1

    def test_update_project(self):
        yarn_id = _add_sample_yarn()
        proj_id = _add_sample_project(yarn_id)
        db.update_project(proj_id, {"status": "W trakcie", "calc_cast_on": 90})
        proj = db.get_project_by_id(proj_id)
        assert proj["status"] == "W trakcie"
        assert proj["calc_cast_on"] == 90

    def test_delete_project(self):
        yarn_id = _add_sample_yarn()
        proj_id = _add_sample_project(yarn_id)
        db.delete_project(proj_id)
        assert db.get_project_by_id(proj_id) is None


# ---------------------------------------------------------------------------
# Yarn check tests (meter-based)
# ---------------------------------------------------------------------------

class TestYarnCheck:
    def test_meter_based_sufficient(self):
        yarn_id = _add_sample_yarn()  # 50g/70m = 140 m/100g
        proj_id = _add_sample_project(yarn_id, required_yarn_g=200, orig_yarn_m_per_100g=140.0)
        # 200g × 140m/100g = 280m required
        # Add 5 skeins = 350m available
        db.add_to_stash({"yarn_id": yarn_id, "colorway": "", "dye_lot": "", "skeins": 5.0})

        check = db.get_yarn_check(proj_id)
        assert check["meter_based"] is True
        assert check["required_m"] == 280
        assert check["available_m"] == 350
        assert check["sufficient"] is True
        assert check["deficit_m"] == 0

    def test_meter_based_insufficient(self):
        yarn_id = _add_sample_yarn()  # 50g/70m = 140 m/100g
        proj_id = _add_sample_project(yarn_id, required_yarn_g=900, orig_yarn_m_per_100g=140.0)
        # 900g × 140/100 = 1260m required
        # Add 10 skeins = 700m available
        db.add_to_stash({"yarn_id": yarn_id, "colorway": "", "dye_lot": "", "skeins": 10.0})

        check = db.get_yarn_check(proj_id)
        assert check["meter_based"] is True
        assert check["required_m"] == 1260
        assert check["available_m"] == 700
        assert check["sufficient"] is False
        assert check["deficit_m"] == 560

    def test_gram_fallback_when_no_meterage(self):
        yarn_id = _add_sample_yarn()
        proj_id = _add_sample_project(yarn_id, required_yarn_g=200, orig_yarn_m_per_100g=0)
        db.add_to_stash({"yarn_id": yarn_id, "colorway": "", "dye_lot": "", "skeins": 5.0})

        check = db.get_yarn_check(proj_id)
        assert check["meter_based"] is False
        assert check["available_g"] == 250  # 5 × 50g
        assert check["sufficient"] is True  # 250g >= 200g

    def test_no_yarn_selected(self):
        yarn_id = _add_sample_yarn()
        proj_id = _add_sample_project(yarn_id, user_yarn_id=None)
        check = db.get_yarn_check(proj_id)
        assert "error" in check


# ---------------------------------------------------------------------------
# Yarn meterage lookup
# ---------------------------------------------------------------------------

class TestYarnMeterageLookup:
    def test_exact_match(self):
        _add_sample_yarn()  # DROPS Alaska, 50g/70m = 140 m/100g
        assert db.lookup_yarn_meterage("Alaska") == 140.0

    def test_partial_match(self):
        _add_sample_yarn()
        assert db.lookup_yarn_meterage("DROPS Alaska") == 140.0

    def test_no_match(self):
        _add_sample_yarn()
        assert db.lookup_yarn_meterage("Nonexistent Yarn") == 0.0

    def test_empty_name(self):
        assert db.lookup_yarn_meterage("") == 0.0


# ---------------------------------------------------------------------------
# Needle tests
# ---------------------------------------------------------------------------

class TestNeedles:
    def test_crud_needle(self):
        nid = db.add_needle({"size_mm": 4.0, "brand": "ChiaoGoo", "cable_type": "Interchangeable", "cable_length_cm": 100})
        needles = db.get_all_needles()
        assert len(needles) == 1
        assert needles[0]["size_mm"] == 4.0

        db.update_needle(nid, {"size_mm": 5.0, "brand": "ChiaoGoo", "cable_type": "Interchangeable", "cable_length_cm": 80})
        needles = db.get_all_needles()
        assert needles[0]["size_mm"] == 5.0

        db.delete_needle(nid)
        assert len(db.get_all_needles()) == 0


# ---------------------------------------------------------------------------
# Cable tests
# ---------------------------------------------------------------------------

class TestCables:
    def test_crud_cable(self):
        cid = db.add_cable({"length_cm": 60, "brand": "ChiaoGoo", "compatible_brand": "ChiaoGoo"})
        cables = db.get_all_cables()
        assert len(cables) == 1
        assert cables[0]["length_cm"] == 60

        db.delete_cable(cid)
        assert len(db.get_all_cables()) == 0
