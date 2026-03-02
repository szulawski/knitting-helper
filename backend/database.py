import os
import sqlite3

# DB file lives one level above backend/
DB_NAME = os.path.join(os.path.dirname(__file__), "..", "knitting_helper.db")


def get_connection():
    return sqlite3.connect(DB_NAME)


def init_db():
    conn = get_connection()
    c = conn.cursor()

    # 1. YARN CATALOGUE
    c.execute('''
        CREATE TABLE IF NOT EXISTS yarns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            brand TEXT,
            weight_category TEXT,
            weight_g INTEGER,
            length_m INTEGER,
            suggested_needles TEXT,
            gauge_stitches REAL,
            gauge_rows REAL
        )
    ''')

    # 2. STASH
    c.execute('''
        CREATE TABLE IF NOT EXISTS stash (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            yarn_id INTEGER,
            colorway TEXT,
            dye_lot TEXT,
            skeins REAL,
            FOREIGN KEY(yarn_id) REFERENCES yarns(id)
        )
    ''')

    # 3. NEEDLES
    c.execute('''
        CREATE TABLE IF NOT EXISTS needles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            size_mm REAL NOT NULL,
            brand TEXT,
            cable_type TEXT DEFAULT 'Brak żyłki',
            cable_length_cm INTEGER DEFAULT 0
        )
    ''')

    # 4. INTERCHANGEABLE NEEDLE CABLES
    c.execute('''
        CREATE TABLE IF NOT EXISTS cables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            length_cm INTEGER NOT NULL,
            brand TEXT,
            compatible_brand TEXT
        )
    ''')

    # 5. PROJECTS
    c.execute('''
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT NOT NULL,
            pattern_name TEXT,
            status TEXT DEFAULT 'Planowany',
            orig_yarn TEXT,
            orig_gauge_sts REAL,
            orig_gauge_rows REAL,
            orig_cast_on INTEGER,
            user_yarn_id INTEGER,
            user_gauge_sts REAL,
            user_gauge_rows REAL,
            target_width_cm REAL,
            target_length_cm REAL,
            calc_cast_on INTEGER,
            calc_rows INTEGER,
            generated_instruction TEXT,
            FOREIGN KEY(user_yarn_id) REFERENCES yarns(id)
        )
    ''')

    # Migrations: add columns that may be missing in older databases
    migrations = [
        "ALTER TABLE needles ADD COLUMN brand TEXT",
        "ALTER TABLE needles ADD COLUMN cable_type TEXT DEFAULT 'Brak żyłki'",
        "ALTER TABLE projects ADD COLUMN generated_instruction TEXT",
        "ALTER TABLE projects ADD COLUMN original_text TEXT",
        "ALTER TABLE projects ADD COLUMN required_yarn_g INTEGER DEFAULT 0",
        "ALTER TABLE projects ADD COLUMN user_needle_mm REAL",
        "ALTER TABLE projects ADD COLUMN orig_needle_mm REAL",
        "ALTER TABLE projects ADD COLUMN selected_size_index INTEGER",
        "ALTER TABLE projects ADD COLUMN selected_size_label TEXT",
        "ALTER TABLE projects ADD COLUMN all_heights_cm TEXT DEFAULT ''",
        "ALTER TABLE projects ADD COLUMN all_total_lengths_cm TEXT DEFAULT ''",
        "ALTER TABLE projects ADD COLUMN garment_type TEXT DEFAULT 'other'",
        "ALTER TABLE projects ADD COLUMN orig_yarn_m_per_100g REAL",
    ]
    for sql in migrations:
        try:
            c.execute(sql)
        except Exception:
            pass

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# PROJECT FUNCTIONS
# ---------------------------------------------------------------------------

def get_all_projects() -> list[dict]:
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('''
        SELECT
            p.id,
            p.project_name,
            p.pattern_name,
            p.status,
            COALESCE(y.brand || ' ' || y.name, '—') AS yarn_name,
            p.calc_cast_on,
            p.calc_rows,
            p.target_width_cm,
            p.target_length_cm
        FROM projects p
        LEFT JOIN yarns y ON p.user_yarn_id = y.id
    ''')
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def get_project_by_id(project_id: int) -> dict | None:
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


def add_project(data: dict) -> int:
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        INSERT INTO projects (
            project_name, pattern_name, status,
            orig_yarn, orig_gauge_sts, orig_gauge_rows, orig_cast_on,
            user_yarn_id, user_gauge_sts, user_gauge_rows,
            target_width_cm, target_length_cm, calc_cast_on, calc_rows,
            original_text, required_yarn_g,
            user_needle_mm, orig_needle_mm,
            selected_size_index, selected_size_label,
            all_heights_cm, all_total_lengths_cm, garment_type,
            orig_yarn_m_per_100g
        ) VALUES (:project_name, :pattern_name, :status,
                  :orig_yarn, :orig_gauge_sts, :orig_gauge_rows, :orig_cast_on,
                  :user_yarn_id, :user_gauge_sts, :user_gauge_rows,
                  :target_width_cm, :target_length_cm, :calc_cast_on, :calc_rows,
                  :original_text, :required_yarn_g,
                  :user_needle_mm, :orig_needle_mm,
                  :selected_size_index, :selected_size_label,
                  :all_heights_cm, :all_total_lengths_cm, :garment_type,
                  :orig_yarn_m_per_100g)
    ''', data)
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


def update_project(project_id: int, fields: dict):
    if not fields:
        return
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [project_id]
    conn = get_connection()
    c = conn.cursor()
    c.execute(f"UPDATE projects SET {set_clause} WHERE id = ?", values)
    conn.commit()
    conn.close()


def delete_project(project_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()


def get_yarn_check(project_id: int) -> dict | None:
    """Return yarn sufficiency data: required vs available — compared in METERS.
    
    Logic:
    1. Convert pattern's required_yarn_g to required meters using orig yarn's m/g ratio
    2. Compute user's available meters from stash (skeins × length_m)
    3. Compare meters — that's the honest comparison across different yarns
    """
    project = get_project_by_id(project_id)
    if not project:
        return None

    required_g = project.get("required_yarn_g") or 0
    yarn_id = project.get("user_yarn_id")
    orig_yarn_m_per_100g = project.get("orig_yarn_m_per_100g") or 0

    if not yarn_id:
        return {"error": "No yarn selected for this project"}

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute("SELECT name, brand, weight_g, length_m FROM yarns WHERE id = ?", (yarn_id,))
    yarn = c.fetchone()

    c.execute(
        "SELECT COALESCE(SUM(skeins), 0) AS total_skeins FROM stash WHERE yarn_id = ?",
        (yarn_id,),
    )
    stash_row = c.fetchone()
    conn.close()

    if not yarn:
        return {"error": "Yarn not found"}

    weight_g_per_skein = yarn["weight_g"] or 0
    length_m_per_skein = yarn["length_m"] or 0
    total_skeins = float(stash_row["total_skeins"])

    # User's yarn: m per 100g
    user_m_per_100g = round(length_m_per_skein / weight_g_per_skein * 100, 1) if weight_g_per_skein > 0 else 0

    # Compute available meters and grams
    available_g = round(total_skeins * weight_g_per_skein)
    available_m = round(total_skeins * length_m_per_skein)

    # If we know orig yarn's meterage, compare in meters (correct!)
    # Otherwise, fall back to gram comparison (inaccurate but better than nothing)
    if orig_yarn_m_per_100g > 0 and weight_g_per_skein > 0 and length_m_per_skein > 0:
        # Convert pattern's grams to meters
        required_m = round(required_g * orig_yarn_m_per_100g / 100)
        sufficient = required_m == 0 or available_m >= required_m
        deficit_m = max(0, required_m - available_m)
        # Also compute how many grams of USER yarn that means
        required_g_user = round(required_m / length_m_per_skein * weight_g_per_skein) if length_m_per_skein > 0 else required_g
        deficit_g_user = round(deficit_m / length_m_per_skein * weight_g_per_skein) if length_m_per_skein > 0 and deficit_m > 0 else 0
    else:
        # Fallback: gram-only comparison (no orig yarn meterage known)
        required_m = 0
        available_m = round(total_skeins * length_m_per_skein) if length_m_per_skein > 0 else 0
        sufficient = required_g == 0 or available_g >= required_g
        deficit_m = 0
        required_g_user = required_g
        deficit_g_user = max(0, required_g - available_g)

    return {
        "yarn_name": f"{yarn['brand']} {yarn['name']}" if yarn else "Unknown",
        "weight_g_per_skein": weight_g_per_skein,
        "length_m_per_skein": length_m_per_skein,
        "total_skeins": total_skeins,
        "available_g": available_g,
        "available_m": available_m,
        "required_g_orig": required_g,
        "required_m": required_m,
        "required_g_user": required_g_user,
        "required_g": required_g_user,  # backward compat
        "sufficient": sufficient,
        "deficit_m": deficit_m,
        "deficit_g": deficit_g_user,
        "orig_yarn_m_per_100g": orig_yarn_m_per_100g,
        "user_m_per_100g": user_m_per_100g,
        "meter_based": orig_yarn_m_per_100g > 0,
    }


def lookup_yarn_meterage(yarn_name: str) -> float:
    """Look up a yarn's meters-per-100g by name matching.
    
    Tries progressively less specific matches:
    1. Full name match
    2. Last significant words (most specific part, e.g. 'Alaska' from 'DROPS Alaska')
    Returns 0 if not found or if weight_g/length_m is missing.
    """
    if not yarn_name:
        return 0.0
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # Strategy 1: Try full name
    c.execute(
        "SELECT weight_g, length_m FROM yarns WHERE name LIKE ? AND weight_g > 0 AND length_m > 0 LIMIT 1",
        (f"%{yarn_name}%",),
    )
    row = c.fetchone()
    if row:
        conn.close()
        return round(row["length_m"] / row["weight_g"] * 100, 1)
    
    # Strategy 2: Try each word starting from the LAST (most specific, e.g. 'Alaska' not 'DROPS')
    words = [w for w in yarn_name.split() if len(w) >= 3]
    for word in reversed(words):
        c.execute(
            "SELECT weight_g, length_m FROM yarns WHERE name LIKE ? AND weight_g > 0 AND length_m > 0 LIMIT 1",
            (f"%{word}%",),
        )
        row = c.fetchone()
        if row:
            conn.close()
            return round(row["length_m"] / row["weight_g"] * 100, 1)
    
    conn.close()
    return 0.0


# ---------------------------------------------------------------------------
# YARN CATALOGUE FUNCTIONS
# ---------------------------------------------------------------------------

def get_all_yarns(brand: str | None = None) -> list[dict]:
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    if brand:
        c.execute("SELECT * FROM yarns WHERE brand = ? ORDER BY name", (brand,))
    else:
        c.execute("SELECT * FROM yarns ORDER BY brand, name")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def get_yarn_brands() -> list[str]:
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT DISTINCT brand FROM yarns WHERE brand IS NOT NULL AND brand != '' ORDER BY brand")
    brands = [row[0] for row in c.fetchall()]
    conn.close()
    return brands


def add_yarn(data: dict) -> int:
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        INSERT INTO yarns (name, brand, weight_category, weight_g, length_m,
                           suggested_needles, gauge_stitches, gauge_rows)
        VALUES (:name, :brand, :weight_category, :weight_g, :length_m,
                :suggested_needles, :gauge_stitches, :gauge_rows)
    ''', data)
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


# ---------------------------------------------------------------------------
# STASH FUNCTIONS
# ---------------------------------------------------------------------------

def get_stash_view() -> list[dict]:
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('''
        SELECT
            s.id,
            y.id        AS yarn_id,
            y.brand,
            y.name      AS yarn_name,
            s.colorway,
            s.dye_lot,
            s.skeins,
            ROUND(s.skeins * y.length_m, 0) AS total_meters
        FROM stash s
        JOIN yarns y ON s.yarn_id = y.id
    ''')
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def add_to_stash(data: dict) -> int:
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO stash (yarn_id, colorway, dye_lot, skeins) VALUES (:yarn_id, :colorway, :dye_lot, :skeins)",
        data,
    )
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


def update_stash_entry(stash_id: int, data: dict):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "UPDATE stash SET colorway = :colorway, dye_lot = :dye_lot, skeins = :skeins WHERE id = :id",
        {**data, "id": stash_id},
    )
    conn.commit()
    conn.close()


def delete_stash_entry(stash_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM stash WHERE id = ?", (stash_id,))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# NEEDLE FUNCTIONS
# ---------------------------------------------------------------------------

def get_all_needles() -> list[dict]:
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM needles")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def add_needle(data: dict) -> int:
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO needles (size_mm, brand, cable_type, cable_length_cm) VALUES (:size_mm, :brand, :cable_type, :cable_length_cm)",
        data,
    )
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


def update_needle(needle_id: int, data: dict):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "UPDATE needles SET size_mm=:size_mm, brand=:brand, cable_type=:cable_type, cable_length_cm=:cable_length_cm WHERE id=:id",
        {**data, "id": needle_id},
    )
    conn.commit()
    conn.close()


def delete_needle(needle_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM needles WHERE id = ?", (needle_id,))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CABLE FUNCTIONS
# ---------------------------------------------------------------------------

def get_all_cables() -> list[dict]:
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM cables")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def add_cable(data: dict) -> int:
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO cables (length_cm, brand, compatible_brand) VALUES (:length_cm, :brand, :compatible_brand)",
        data,
    )
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


def delete_cable(cable_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM cables WHERE id = ?", (cable_id,))
    conn.commit()
    conn.close()


init_db()
