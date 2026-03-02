from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
import math
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import llm_parser
import calculator
import database as db

router = APIRouter()


# ---------------------------------------------------------------------------
# Hat instruction HTML template (no LLM — deterministic output)
# ---------------------------------------------------------------------------

def _render_hat_instruction(
    yarn_name: str,
    needle_mm: float,
    width_cm: float,
    total_length_cm: float,
    start_sts: int,
    target_cm: float,
    target_rows: int,
    rnd1_sts: int,
    rnd5_sts: int,
    rnd9_sts: int,
    rnd12_sts: int,
    rnd14_sts: int,
    rnd12_remainder: int = 0,
    rnd14_remainder: int = 0,
    height_from_pattern: bool = False,
) -> str:
    needle = f"{needle_mm} mm" if needle_mm else "(sprawdź we wzorze)"
    width = f"ok. {width_cm} cm" if width_cm else "—"
    total_len = f"ok. {total_length_cm} cm" if total_length_cm else "—"
    rows_info = f" (czyli około <strong>{target_rows}</strong> rzędów)" if target_rows else ""

    # Height instruction: either user-specified, from original pattern, or unknown
    if target_cm:
        height_note = "" if not height_from_pattern else " (z oryginalnego wzoru)"
        height_line = (
            f"Dziergaj w ten sposób, aż czapka osiągnie wysokość "
            f"<strong>{target_cm} cm</strong>{height_note}{rows_info}."
        )
    else:
        height_line = (
            "Dziergaj w ten sposób do wysokości podanej w oryginalnym wzorze."
        )

    # Remainder detail for rnd 12 and rnd 14
    if rnd12_remainder:
        rnd12_detail = (
            f", aż zostanie <strong>{rnd12_remainder}</strong> oczko — "
            f"zakończ przerabiając to oczko na prawo"
        )
    else:
        rnd12_detail = ""

    if rnd14_remainder:
        rnd14_detail = (
            f", aż zostanie <strong>{rnd14_remainder}</strong> oczko — "
            f"zakończ przerabiając to oczko na prawo"
        )
    else:
        rnd14_detail = ""

    return f"""<h3>Materiały</h3>
<ul>
  <li><strong>Włóczka:</strong> {yarn_name}</li>
  <li><strong>Druty:</strong> {needle} (pończosznicze lub z żyłką do Magic Loop)</li>
</ul>

<h3>Wymiary (szacowane)</h3>
<ul>
  <li><strong>Szerokość (na płasko):</strong> {width}</li>
  <li><strong>Długość całkowita:</strong> {total_len} (przed wywinięciem)</li>
</ul>

<h3>Instrukcja Krok po Kroku</h3>

<strong>Krok 1: Nabieranie oczek</strong>
<p>Nabierz <strong>{start_sts}</strong> oczek na druty <strong>{needle}</strong>. Połącz w kółko, uważając, aby nie skręcić robótki.</p>

<strong>Krok 2: Główna część czapki (Ściągacz)</strong>
<p>Przerabiaj ściągaczem (2 oczka prawe, 2 oczka lewe) przez całe okrążenie. {height_line} Zostało Ci teraz do zrobienia około 4 cm czubka.</p>

<strong>Krok 3: Zamykanie czubka czapki</strong>
<p>Kształtuj czubek, wykonując redukcje w następujących okrążeniach:</p>
<ul>
  <li><strong>Okrążenie 1:</strong> W każdej grupie 2 oczek lewych przerób 2 oczka razem na lewo. (Na drutach zostaje <strong>{rnd1_sts}</strong> oczek).</li>
  <li><strong>Okrążenia 2, 3 i 4:</strong> Przerabiaj oczka tak, jak schodzą z drutu (prawe na prawo, lewe na lewo).</li>
  <li><strong>Okrążenie 5:</strong> W każdej grupie 2 oczek prawych przerób 2 oczka razem na prawo. (Na drutach zostaje <strong>{rnd5_sts}</strong> oczek).</li>
  <li><strong>Okrążenia 6, 7 i 8:</strong> Przerabiaj oczka tak, jak schodzą z drutu (prawe na prawo, lewe na lewo).</li>
  <li><strong>Okrążenie 9:</strong> Przerób każde 2 kolejne oczka razem na prawo. (Na drutach zostaje <strong>{rnd9_sts}</strong> oczek).</li>
  <li><strong>Okrążenia 10 i 11:</strong> Przerób wszystkie oczka na prawo.</li>
  <li><strong>Okrążenie 12:</strong> Przerabiaj każde 2 kolejne oczka razem na prawo{rnd12_detail}. (Na drutach zostaje <strong>{rnd12_sts}</strong> oczek).</li>
  <li><strong>Okrążenie 13:</strong> Przerób wszystkie oczka na prawo.</li>
  <li><strong>Okrążenie 14:</strong> Przerabiaj każde 2 kolejne oczka razem na prawo{rnd14_detail}. (Na drutach zostaje <strong>{rnd14_sts}</strong> oczek).</li>
</ul>

<strong>Krok 4: Wykończenie</strong>
<p>Odetnij nitkę zostawiając dłuższy ogonek. Przeciągnij ją przez pozostałe <strong>{rnd14_sts}</strong> oczek na drutach, mocno zaciśnij i zabezpiecz nitkę po lewej stronie czapki. Wywiń dolny brzeg czapki na około 4-5 cm na prawą stronę.</p>"""


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------

class ParseTextRequest(BaseModel):
    text: str


class GenerateRequest(BaseModel):
    project_id: int
    original_text: Optional[str] = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/parse-pattern")
def parse_pattern_text(body: ParseTextRequest):
    """Parse raw pattern text and return structured data."""
    result = llm_parser.parse_pattern_text(body.text)
    if not result:
        raise HTTPException(status_code=500, detail="LLM parsing failed – check API key")
    return result.model_dump()


@router.post("/parse-pattern-pdf")
async def parse_pattern_pdf(file: UploadFile = File(...)):
    """Accept a PDF upload, extract text, then parse with LLM. Returns parsed data + raw text."""
    try:
        import PyPDF2
        import io
        contents = await file.read()
        reader = PyPDF2.PdfReader(io.BytesIO(contents))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"PDF read error: {e}")

    try:
        result = llm_parser.parse_pattern_text(text)
    except llm_parser.LLMRateLimitError as e:
        raise HTTPException(status_code=429, detail=str(e))

    if not result:
        raise HTTPException(status_code=500, detail="LLM parsing failed – check API key and provider config")
    return {**result.model_dump(), "raw_text": text}


@router.post("/generate-instruction")
def generate_instruction(body: GenerateRequest):
    """
    Generate an adapted step-by-step knitting instruction for a project.
    - For hats: deterministic Python template (no LLM)
    - For other garment types: LLM-based generation with pre-calculated values
    """
    project = db.get_project_by_id(body.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    orig_sts = project.get("orig_cast_on") or 0
    new_sts = project.get("calc_cast_on") or 0
    orig_gauge = project.get("orig_gauge_sts") or 17.0
    new_gauge = project.get("user_gauge_sts") or 17.0
    target_length = project.get("target_length_cm") or 0
    new_rows = project.get("calc_rows") or 0
    user_needle_mm = project.get("user_needle_mm") or 0
    orig_needle_mm = project.get("orig_needle_mm") or 0
    selected_size_index = project.get("selected_size_index") or 0
    selected_size_label = project.get("selected_size_label") or ""
    user_gauge_rows = project.get("user_gauge_rows") or 0
    all_heights_cm = project.get("all_heights_cm") or ""
    all_total_lengths_cm = project.get("all_total_lengths_cm") or ""
    garment_type = project.get("garment_type") or "other"

    # --- Fallback height from pattern when user didn't enter target length ---
    height_from_pattern = False
    if not target_length and all_heights_cm and selected_size_index:
        try:
            clean = all_heights_cm.replace("(", "").replace(")", "")
            heights = [float(x.strip()) for x in clean.split("-") if x.strip()]
            idx = selected_size_index - 1
            if 0 <= idx < len(heights):
                target_length = heights[idx]
                height_from_pattern = True
        except (ValueError, IndexError):
            pass

    # --- Row calculation for target length ---
    target_rows = 0
    if target_length and user_gauge_rows:
        target_rows = round(target_length * (user_gauge_rows / 10))
    elif new_rows:
        target_rows = new_rows

    # Use original_text from request if provided, otherwise fall back to DB
    original_text = (body.original_text or "").strip() or (project.get("original_text") or "")

    # --- Common template variables ---
    needle_mm = user_needle_mm or orig_needle_mm or 0
    yarn_name = project.get("orig_yarn") or "włóczka z wzoru"
    width_cm = round(new_sts / new_gauge * 10, 1) if new_gauge else 0

    # =====================================================================
    # HAT → deterministic template (no LLM)
    # =====================================================================
    if garment_type == "hat":
        start_sts = new_sts
        rnd1_sts = int(start_sts * 0.75)
        rnd5_sts = int(start_sts * 0.50)
        rnd9_sts = math.floor(rnd5_sts / 2)
        rnd12_sts = math.ceil(rnd9_sts / 2)
        rnd14_sts = math.ceil(rnd12_sts / 2)
        rnd12_remainder = rnd9_sts % 2
        rnd14_remainder = rnd12_sts % 2
        total_length_cm = round(target_length + 4) if target_length else 0

        instruction = _render_hat_instruction(
            yarn_name=yarn_name,
            needle_mm=needle_mm,
            width_cm=width_cm,
            total_length_cm=total_length_cm,
            start_sts=new_sts,
            target_cm=target_length,
            target_rows=target_rows,
            rnd1_sts=rnd1_sts,
            rnd5_sts=rnd5_sts,
            rnd9_sts=rnd9_sts,
            rnd12_sts=rnd12_sts,
            rnd14_sts=rnd14_sts,
            rnd12_remainder=rnd12_remainder,
            rnd14_remainder=rnd14_remainder,
            height_from_pattern=height_from_pattern,
        )
    # =====================================================================
    # OTHER garment types → 3-step pipeline (Extract → Calculate → HTML)
    # =====================================================================
    else:
        if not original_text:
            raise HTTPException(
                status_code=400,
                detail="Brak tekstu wzoru — pipeline potrzebuje original_text",
            )

        # Determine which size to extract for
        target_size = selected_size_label or "smallest"

        try:
            # Step 1: LLM extracts milestones as JSON (no math)
            extracted = llm_parser.extract_pattern_data_via_llm(
                original_text, target_size
            )

            # Step 2: Pure math — recalculate stitch counts
            calculated = calculator.calculate_new_milestones(
                extracted, new_gauge
            )

            # Enrich with project context for a better HTML output
            calculated["user_needle_mm"] = user_needle_mm or orig_needle_mm or 0
            calculated["target_length_cm"] = target_length
            calculated["target_rows"] = target_rows

            # Step 3: LLM generates Polish HTML from pre-calculated JSON (no math)
            instruction = llm_parser.generate_html_instruction(calculated)

        except Exception as e:
            print(f"[pipeline] Error: {e}")
            # Fallback to legacy single-shot generation
            print("[pipeline] Falling back to legacy generate_adapted_pattern")
            instruction = llm_parser.generate_adapted_pattern(
                original_text=original_text,
                orig_sts=orig_sts,
                new_sts=new_sts,
                orig_gauge=orig_gauge,
                new_gauge=new_gauge,
                target_length_cm=target_length,
                new_rows=new_rows,
                user_needle_mm=user_needle_mm,
                orig_needle_mm=orig_needle_mm,
                selected_size_index=selected_size_index,
                selected_size_label=selected_size_label,
                target_rows=target_rows,
            )

    # Persist instruction back to DB
    db.update_project(body.project_id, {"generated_instruction": instruction})

    return {"instruction": instruction}
