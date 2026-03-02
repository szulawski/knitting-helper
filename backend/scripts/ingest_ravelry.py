#!/usr/bin/env python3
"""Bulk yarn importer from the Ravelry API.

Usage:
    cd <project-root>
    python backend/scripts/ingest_ravelry.py

Requires RAVELRY_USER and RAVELRY_PASS in the root .env file.
"""
import os
import sys
import time
import requests
import urllib3
from dotenv import load_dotenv

# Resolve paths relative to this script
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_BACKEND_DIR = os.path.dirname(_SCRIPT_DIR)  # backend/
_PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)  # project root

sys.path.insert(0, _BACKEND_DIR)
import database as db

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Load .env from project root (where RAVELRY_USER/PASS live)
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))
# Also try backend/.env as fallback
load_dotenv(os.path.join(_BACKEND_DIR, ".env"))

USER = os.getenv("RAVELRY_USER")
PASS = os.getenv("RAVELRY_PASS")

POPULAR_BRANDS = [
    "Drops", "Sandnes Garn", "Malabrigo", "Scheepjes", "Isager", "House (Finland)"
]


def fetch_and_save_brand(brand_name):
    print(f"\nSzukam włóczek marki: {brand_name}...")

    page = 1
    total_brand_added = 0

    while True:
        # --- STAGE 1: search for page `page` ---
        search_url = "https://api.ravelry.com/yarns/search.json"
        params = {
            "query": brand_name,
            "page_size": 50,
            "sort": "projects",
            "page": page
        }
        res = requests.get(search_url, params=params, auth=(USER, PASS), verify=False)

        if res.status_code != 200:
            print(f"Błąd API przy szukaniu {brand_name} (Strona {page}): {res.status_code}")
            break

        data = res.json()
        search_results = data.get("yarns", [])

        if not search_results:
            break  # No more results – exit loop

        # Extract IDs and join them with a plus sign
        yarn_ids = [str(y.get("id")) for y in search_results if y.get("id")]
        if not yarn_ids:
            break

        ids_string = "+".join(yarn_ids)

        # --- STAGE 2: deep fetch full data for the current page ---
        full_url = f"https://api.ravelry.com/yarns.json?ids={ids_string}"
        full_res = requests.get(full_url, auth=(USER, PASS), verify=False)

        if full_res.status_code != 200:
            print(f"Błąd pobierania szczegółów (Strona {page}): {full_res.status_code}")
            break

        full_yarns_dict = full_res.json().get("yarns", {})

        conn = db.get_connection()
        c = conn.cursor()
        page_added = 0

        for y_id, yarn in full_yarns_dict.items():
            name = yarn.get("name", "")
            brand = yarn.get("yarn_company", {}).get("name", brand_name)

            yarn_weight_obj = yarn.get("yarn_weight", {})
            weight_category = yarn_weight_obj.get("name", "Brak danych") if yarn_weight_obj else "Brak danych"
            suggested_needles = yarn_weight_obj.get("knitting_needle_name", "") if yarn_weight_obj else ""

            weight_g = yarn.get("grams", 0) or 0
            yardage = yarn.get("yardage", 0) or 0
            length_m = int(yardage * 0.9144)

            min_g = yarn.get("min_gauge")
            max_g = yarn.get("max_gauge")

            if min_g and max_g and min_g != max_g:
                gauge_stitches = round((min_g + max_g) / 2.0, 1)
            else:
                gauge_stitches = min_g or max_g or yarn.get("gauge") or 0.0

            gauge_rows = 0.0

            if not name or weight_g == 0:
                continue

            try:
                c.execute("SELECT id FROM yarns WHERE name=? AND brand=?", (name, brand))
                if c.fetchone() is None:
                    c.execute('''
                        INSERT INTO yarns (name, brand, weight_category, weight_g, length_m, suggested_needles, gauge_stitches, gauge_rows)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (name, brand, weight_category, weight_g, length_m, suggested_needles, gauge_stitches, gauge_rows))
                    page_added += 1
                    total_brand_added += 1
            except Exception as e:
                print(f"Błąd zapisu dla {name}: {e}")

        conn.commit()
        conn.close()

        # Check paginator to decide whether to continue
        paginator = data.get("paginator", {})
        page_count = paginator.get("page_count", 1)

        print(f"   -> Zapisano {page_added} włóczek (Strona {page} z {page_count})")

        if page >= page_count:
            break  # Reached last page

        page += 1
        time.sleep(1)  # Rate-limit: pause between pages

    print(f"Łącznie zapisano {total_brand_added} nowych włóczek marki '{brand_name}'.")
    return total_brand_added


def bulk_ingest():
    print("Rozpoczynam masowy import włóczek...")
    total_added = 0
    for brand_name in POPULAR_BRANDS:
        added = fetch_and_save_brand(brand_name)
        total_added += added
        time.sleep(2)  # Extra pause between brands
    print(f"\nKONIEC! Łącznie dodano {total_added} włóczek do bazy.")


if __name__ == "__main__":
    if not USER or not PASS:
        print("Brak kluczy API w pliku .env!")
    else:
        print("=== Ravelry Ingestor (z paginacją) ===")
        print("1. Pobierz jedną konkretną markę")
        print("2. MASOWY IMPORT (lista w kodzie)")
        choice = input("Wybór (1/2): ")
        if choice == '1':
            brand_name = input("Podaj nazwę marki: ")
            fetch_and_save_brand(brand_name)
        elif choice == '2':
            bulk_ingest()
