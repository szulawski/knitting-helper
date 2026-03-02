"""
LLM integration for parsing knitting patterns and generating instructions.

Supported providers (set LLM_PROVIDER in .env):
  gemini  – Google Gemini via google-genai (default, model: gemini-2.5-flash, pay-as-you-go)
  ollama  – local Ollama via OpenAI-compatible API at OLLAMA_BASE_URL
  groq    – Groq cloud (fast, free tier) via GROQ_API_KEY

For Ollama: install from https://ollama.com and run e.g. `ollama pull mistral`
For Groq:   get a free API key at https://console.groq.com
"""

import json
import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()


class LLMRateLimitError(Exception):
    """Raised when the LLM provider returns a rate-limit / quota error."""
    pass


class PatternData(BaseModel):
    thought_process: str = Field(
        description="Step-by-step reasoning. Where did you find the yarn? The gauge? The cast-on instructions? The yarn quantity?"
    )
    pattern_name: str = Field(description="Name of the pattern")
    suggested_yarn: str = Field(description="Recommended yarn (e.g. DROPS Air)")
    garment_type: str = Field(
        default="other",
        description="Type of garment: 'hat' (czapka), 'sweater' (sweter/pulower), 'cardigan' (kardigan), "
                    "'blanket' (kocyk/koc), 'dress' (sukienka), 'socks' (skarpety), 'scarf' (szalik/komin), or 'other'."
    )
    gauge_sts: float = Field(description="Stitches per 10 cm in gauge swatch (number only)")
    gauge_rows: float = Field(description="Rows per 10 cm in gauge swatch (number, 0 if not stated)")
    main_needles_mm: float = Field(description="Main needle size in mm (number only)")
    cast_on_sts_smallest: int = Field(
        description="Cast-on stitch count for the main piece (back panel for cardigans/sweaters, body for hats). "
                    "If multiple sizes are given (e.g. 120-128-136), return ONLY the first number (120)."
    )
    all_cast_on_sts: str = Field(
        description="Full size string from the pattern for the main piece, e.g. '78-82-88-92-98-102'. "
                    "Use dash separator even if original uses parentheses like '99 (107, 115, 123, 131)'."
    )
    size_labels: str = Field(
        default="",
        description="Human-readable size labels from the pattern, matching the order of all_cast_on_sts. "
                    "Semicolon-separated. Examples: 'S;M;L;XL;2XL' or '0/1 lat (34/38 cm);1/3 lat (40/42 cm)'. "
                    "For patterns like 'S (M, L, 1X, 2X)' → 'S;M;L;1X;2X'. Empty string if only one size."
    )
    yarn_grams_all_sizes: str = Field(
        description="Full yarn quantity string from the pattern, e.g. '650-750-800' (in grams) or '6-7-8 balls'. "
                    "Include unit if not grams. Empty string if not stated."
    )
    yarn_grams_smallest: int = Field(
        description="Yarn quantity for the smallest size (first number from the range). "
                    "In grams if available, otherwise in balls/skeins. 0 if not stated."
    )
    stitch_repeat: int = Field(
        default=1,
        description="Stitch pattern repeat count. For 2x2 rib (ściągacz 2x2) = 4. For 1x1 rib = 2. For stockinette = 1. "
                    "For cables/lace, use the full pattern repeat width in stitches."
    )
    all_heights_cm: str = Field(
        default="",
        description="Body height before shaping (e.g. before crown decreases for a hat, or armhole height for a sweater), "
                    "for all sizes, dash-separated, e.g. '16-18-19-20 (20-21)'. Empty if not stated."
    )
    all_total_lengths_cm: str = Field(
        default="",
        description="Total finished length/height for all sizes, e.g. '70-71-72.5-73.5-75' cm. Empty if not stated."
    )


def _parse_prompt(pattern_text: str) -> str:
    return f"""Jesteś analitykiem technicznym wzorów dziewiarskich. Przeczytaj uważnie poniższy tekst wzoru.
Wzór może być po polsku LUB po angielsku — analizuj w języku oryginału, ale odpowiedzi zawsze daj w polach JSON.

Najpierw w polu 'thought_process' zacytuj fragmenty tekstu, w których znalazłeś:
- próbkę (gauge),
- moment nabierania oczek (cast on) głównego elementu,
- ilość włóczki.
Pamiętaj, że instrukcja nabierania oczek często znajduje się w sekcji 'KORPUS', 'KARCZEK' (Yoke),
'TYŁ/PRZEÓD', 'BACK' lub 'BODY', a nie na samej górze.
Jeśli wzór podaje liczby dla wielu rozmiarów (np. 100-110-120 lub 99 (107, 115)),
w polu 'cast_on_sts_smallest' wpisz wyłącznie pierwszą cyfrę (dla najmniejszego rozmiaru).

W polu 'garment_type' określ typ wyrobu:
- 'hat' = czapka, beret
- 'sweater' = sweter, pulower (na okrągło lub dwustronny)
- 'cardigan' = kardigan, rozpinany sweter
- 'blanket' = kocyk, koc, narzuta
- 'dress' = sukienka, tunika
- 'socks' = skarpety
- 'scarf' = szalik, komin, chusta
- 'other' = inne

W polu 'all_cast_on_sts' użyj myślników jako separatora.
Jeśli wzór używa formatu nawiasowego, np. '99 (107, 115, 123, 131)',
zamień na: '99-107-115-123-131'.
Dla kardiganu/swetra podaj cast-on GŁÓWNEGO elementu (tyl/body), nie frontów czy rękawów.

W polu 'size_labels' podaj etykiety rozmiarów oddzielone średnikiem (;).
Jeśli wzór podaje 'S (M, L, 1X, 2X)' → 'S;M;L;1X;2X'.
Jeśli '0/1 lat, obwód 34/38 cm; 1/3 lat, 40/42 cm' → '0/1 lat (34/38 cm);1/3 lat (40/42 cm)'.
Jeśli jest tylko jeden rozmiar, zostaw puste.

W polu 'stitch_repeat' podaj powtórzenie wzoru ściegu:
- ściągacz 2x2 (2 prawe / 2 lewe, k2p2 rib) → 4
- ściągacz 1x1 (k1p1 rib) → 2
- gładki/jersey/stockinette → 1
- warkocz lub fantazyjny → podaj pełną szerokość powtórzenia wzoru w oczkach

W polu 'all_heights_cm' podaj wysokość głównej części robótki PRZED kształtowaniem.
Przykłady: przed zamykaniem czubka czapki, przed pachami swetra, do pachy kardiganu.
Jeśli wzór mówi 'until piece measures about 17 in. (43 cm) from beg' → '43'.
Dla wielu rozmiarów: '43-43-43-43-43' (jeśli taka sama) lub '40-42-43-44-45'.
Myślniki jako separator. Puste jeśli brak danych.

W polu 'all_total_lengths_cm' podaj całkowitą długość gotowego wyrobu.
Patrz na 'Finished Length', 'Długość całkowita', 'Total length' we wzorze.
Myślniki jako separator. Puste jeśli brak danych.

TEKST WZORU:
{pattern_text}
"""


def _generate_prompt(
    original_text: str,
    orig_sts: int, new_sts: int,
    orig_gauge: float, new_gauge: float,
    target_length_cm: float, new_rows: int,
    user_needle_mm: float = 0,
    orig_needle_mm: float = 0,
    selected_size_index: int = 0,
    selected_size_label: str = "",
    target_rows: int = 0,
) -> str:
    # Determine needle text
    needle_mm = user_needle_mm if user_needle_mm else orig_needle_mm
    needle_text = f"{needle_mm} mm" if needle_mm else "(z oryginalnego wzoru)"

    # Determine length / rows text
    if target_rows and target_length_cm:
        length_text = f"{target_rows} rzędów (ok. {target_length_cm} cm)"
    elif target_length_cm:
        length_text = f"ok. {target_length_cm} cm"
    elif new_rows:
        length_text = f"{new_rows} rzędów"
    else:
        length_text = "(zachowaj z oryginalnego wzoru)"

    # Size selection instruction
    if selected_size_index:
        ratio = new_sts / orig_sts if orig_sts else 1.0
        size_instruction = (
            f"\nWAŻNE — WYBÓR ROZMIARU:\n"
            f"Wzór podaje wartości dla wielu rozmiarów (np. \"66-75-78-81 (87-93)\").\n"
            f"Użytkownik wybrał rozmiar #{selected_size_index} ({selected_size_label}).\n"
            f"Z KAŻDEJ takiej listy wypisz TYLKO wartość na pozycji #{selected_size_index}, "
            f"potem przeskaluj ×{ratio:.3f} i zaokrąglij. NIGDY nie kopiuj pełnych list rozmiarów.\n"
        )
    else:
        size_instruction = ""

    return f"""Jesteś profesjonalnym ekspertem dziewiarstwa. Twoim zadaniem jest wygenerowanie
zaktualizowanej instrukcji robótki na podstawie przeliczonych wartości.

ZASADY KRYTYCZNE:
1. Przelicz WSZYSTKIE liczby oczek proporcjonalnie do zmiany próbki (ratio = {new_sts}/{orig_sts} = {new_sts/orig_sts:.3f} jeśli oryginał > 0).
   Dla każdej liczby oczek w oryginalnym wzorze: nowa_wartość = round(oryginalna × ratio).
2. Zwróć kod w CZYSTYM formacie HTML (używaj <h3>, <p>, <ul>, <li>, <strong>).
3. NIE używaj znaczników Markdown (żadnych ```html, żadnych gwiazdek **, żadnych nagłówków ##).
4. NIGDY nie owijaj odpowiedzi w blok kodu. Odpowiedź MUSI zaczynać się od <h3> lub <p>.
5. Zachowaj WSZYSTKIE kroki z oryginalnego wzoru (nabieranie, kształtowanie, bind off, wykończenie).
6. Przetłumacz instrukcję na polski jeśli oryginał jest po angielsku.
{size_instruction}
DANE WEJŚCIOWE:
- Druty: {needle_text}
- Główne nabieranie oczek: {orig_sts} → po przeliczeniu: {new_sts}
- Docelowa długość/wysokość: {length_text}
- Oryginalna próbka: {orig_gauge} oczek/10 cm → użytkownik: {new_gauge} oczek/10 cm
{f"- Druty zmienione z {orig_needle_mm} mm na {user_needle_mm} mm" if user_needle_mm and orig_needle_mm and user_needle_mm != orig_needle_mm else ""}
{f"- Wybrany rozmiar: #{selected_size_index} ({selected_size_label})" if selected_size_index else ""}

ORYGINALNY TEKST WZORU:
{original_text}

Na podstawie powyższego wzoru wygeneruj pełną instrukcję krok po kroku w HTML,
z przeliczonymi wartościami oczek. Zachowaj strukturę oryginalnego wzoru
(poszczególne elementy: tył, przód, rękawy itp. jeśli dotyczy).
Zacznij od <h3>.
"""


# ---------------------------------------------------------------------------
# Provider: Gemini
# ---------------------------------------------------------------------------

def _gemini_parse(pattern_text: str) -> "PatternData | None":
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not set")
        return None

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    client = genai.Client(api_key=api_key)
    try:
        response = client.models.generate_content(
            model=model,
            contents=_parse_prompt(pattern_text),
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=PatternData,
                temperature=0.1,
            ),
        )
        return PatternData.model_validate_json(response.text)
    except Exception as e:
        print(f"[llm] Gemini FULL error: {type(e).__name__}: {e}")
        msg = str(e)
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
            raise LLMRateLimitError(_gemini_friendly(e))
        return None


def _gemini_generate(prompt: str) -> str:
    from google import genai

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return "Błąd: Brak klucza GEMINI_API_KEY w pliku .env"

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    client = genai.Client(api_key=api_key)
    try:
        response = client.models.generate_content(model=model, contents=prompt)
        return response.text
    except Exception as e:
        print(f"[llm] Gemini generate FULL error: {type(e).__name__}: {e}")
        msg = str(e)
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
            raise LLMRateLimitError(_gemini_friendly(e))
        return _gemini_friendly(e)


def _gemini_friendly(e: Exception) -> str:
    msg = str(e)
    if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
        if "PerDay" in msg or "daily" in msg.lower():
            return (
                "Błąd: Wyczerpano dzienny limit zapytań Gemini. "
                "Spróbuj jutro lub zmień LLM_PROVIDER=ollama / LLM_PROVIDER=groq w pliku backend/.env."
            )
        return "Błąd: Przekroczono limit zapytań Gemini (429). Odczekaj chwilę i spróbuj ponownie."
    return f"Błąd Gemini: {e}"


# ---------------------------------------------------------------------------
# Provider: OpenAI-compatible (Ollama + Groq)
# ---------------------------------------------------------------------------

def _oai_client():
    from openai import OpenAI

    if LLM_PROVIDER == "ollama":
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        return OpenAI(base_url=base_url, api_key="ollama", timeout=120.0)

    if LLM_PROVIDER == "groq":
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY not set in backend/.env")
        return OpenAI(base_url="https://api.groq.com/openai/v1", api_key=api_key)

    raise RuntimeError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")


def _oai_model() -> str:
    """Return the model name for the current provider using provider-specific env vars."""
    if LLM_PROVIDER == "groq":
        return os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    if LLM_PROVIDER == "ollama":
        return os.getenv("OLLAMA_MODEL", "gemma2:9b")
    # Fallback
    return os.getenv("LLM_MODEL", "gemma2:9b")


def _extract_json(text: str) -> str:
    """Extract the first JSON object from a text that may contain markdown fences or prose."""
    import re
    # Try markdown code block first
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        return m.group(1)
    # Fall back to first { ... } block
    start = text.find("{")
    if start != -1:
        depth = 0
        for i, ch in enumerate(text[start:], start):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
    return text


def _strip_markdown_fences(text: str) -> str:
    """Strip markdown code fences (```html ... ```) that LLMs sometimes wrap around HTML output."""
    import re
    # Remove ```html ... ``` wrapping
    m = re.match(r"^\s*```(?:html)?\s*\n?(.*?)\n?\s*```\s*$", text, re.DOTALL)
    if m:
        return m.group(1).strip()
    return text.strip()


def _oai_parse(pattern_text: str) -> "PatternData | None":
    # For local Ollama models truncate long patterns to avoid incomplete JSON
    if LLM_PROVIDER == "ollama" and len(pattern_text) > 5000:
        pattern_text = pattern_text[:5000] + "\n[...tekst skrócony do 5000 znaków...]"

    # Build a compact field list so the model knows exactly what to fill in
    fields_example = (
        '{\n'
        '  "thought_process": "...",\n'
        '  "pattern_name": "...",\n'
        '  "suggested_yarn": "...",\n'
        '  "garment_type": "hat|sweater|cardigan|blanket|dress|socks|scarf|other",\n'
        '  "gauge_sts": 0.0,\n'
        '  "gauge_rows": 0.0,\n'
        '  "main_needles_mm": 0.0,\n'
        '  "cast_on_sts_smallest": 0,\n'
        '  "all_cast_on_sts": "...",\n'
        '  "size_labels": "S;M;L;XL",\n'
        '  "yarn_grams_all_sizes": "...",\n'
        '  "yarn_grams_smallest": 0,\n'
        '  "stitch_repeat": 1,\n'
        '  "all_heights_cm": "...",\n'
        '  "all_total_lengths_cm": "..."\n'
        '}'
    )
    prompt = (
        _parse_prompt(pattern_text)
        + f"\n\nRespond with ONLY a JSON object in exactly this shape (fill in real values from the pattern text):\n{fields_example}"
    )
    try:
        client = _oai_client()
        kwargs: dict = dict(
            model=_oai_model(),
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
        )
        # Groq supports json_object mode reliably; Ollama/Mistral does not
        if LLM_PROVIDER == "groq":
            kwargs["response_format"] = {"type": "json_object"}
        # Ollama local models: explicit token budget + override context to avoid 128K KV cache
        if LLM_PROVIDER == "ollama":
            kwargs["max_tokens"] = 4096
            kwargs["extra_body"] = {"num_ctx": 8192}
        resp = client.chat.completions.create(**kwargs)
        raw = resp.choices[0].message.content or ""
        raw = _extract_json(raw)
        return PatternData.model_validate_json(raw)
    except Exception as e:
        msg = str(e)
        # Groq sometimes returns 401 when rate-limited instead of 429
        if LLM_PROVIDER == "groq" and ("401" in msg or "invalid_api_key" in msg):
            print(f"WARNING: groq parse error: {e}")
            print("  → Groq 401 może oznaczać przekroczony limit lub wygasły klucz. Sprawdź https://console.groq.com")
        else:
            print(f"WARNING: {LLM_PROVIDER} parse error: {e}")
        return None


def _oai_generate(prompt: str) -> str:
    try:
        client = _oai_client()
        kwargs: dict = dict(
            model=_oai_model(),
            messages=[{"role": "user", "content": prompt}],
        )
        if LLM_PROVIDER == "ollama":
            kwargs["max_tokens"] = 4096
            kwargs["extra_body"] = {"num_ctx": 8192}
        resp = client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""
    except Exception as e:
        return f"Błąd {LLM_PROVIDER}: {e}"


# ---------------------------------------------------------------------------
# Fallback chain helpers
# ---------------------------------------------------------------------------

def _fallback_chain() -> list[str]:
    """
    Return ordered list of fallback providers to try after primary fails.
    Groq is checked first (fast, large model); Ollama is last resort (local).
    """
    chain = []
    if os.getenv("GROQ_API_KEY"):
        chain.append("groq")
    # Check if Ollama is reachable
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    try:
        import urllib.request
        urllib.request.urlopen(ollama_url.replace("/v1", "/api/tags"), timeout=2)
        chain.append("ollama")
    except Exception:
        pass
    return chain


def _with_provider(provider: str, fn, *args):
    """Run fn(*args) with LLM_PROVIDER temporarily set to `provider`."""
    import llm_parser as _self
    orig = _self.LLM_PROVIDER
    _self.LLM_PROVIDER = provider
    try:
        return fn(*args)
    finally:
        _self.LLM_PROVIDER = orig


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_pattern_text(pattern_text: str) -> PatternData | None:
    provider = LLM_PROVIDER
    model_label = os.getenv("GEMINI_MODEL", "gemini-2.5-flash") if provider == "gemini" else _oai_model()
    print(f"[llm] provider={provider} model={model_label} → parse")
    try:
        if provider == "gemini":
            return _gemini_parse(pattern_text)
        return _oai_parse(pattern_text)
    except LLMRateLimitError as e:
        chain = _fallback_chain() if provider == "gemini" else []
        for fallback in chain:
            print(f"[llm] {provider} rate-limited — trying fallback: {fallback}")
            try:
                result = _with_provider(fallback, _oai_parse, pattern_text)
                if result:
                    return result
            except Exception as fe:
                print(f"[llm] fallback {fallback} failed: {fe}")
        raise  # all fallbacks exhausted


def generate_adapted_pattern(
    original_text: str,
    orig_sts: int,
    new_sts: int,
    orig_gauge: float,
    new_gauge: float,
    target_length_cm: float,
    new_rows: int,
    user_needle_mm: float = 0,
    orig_needle_mm: float = 0,
    selected_size_index: int = 0,
    selected_size_label: str = "",
    target_rows: int = 0,
) -> str:
    """Legacy single-shot LLM generation. Kept for reference / simple patterns."""
    provider = LLM_PROVIDER
    print(f"[llm] provider={provider} → generate (legacy)")
    prompt = _generate_prompt(
        original_text, orig_sts, new_sts,
        orig_gauge, new_gauge, target_length_cm, new_rows,
        user_needle_mm, orig_needle_mm,
        selected_size_index, selected_size_label,
        target_rows,
    )
    try:
        if provider == "gemini":
            raw = _gemini_generate(prompt)
        else:
            raw = _oai_generate(prompt)
        return _strip_markdown_fences(raw)
    except LLMRateLimitError as e:
        chain = _fallback_chain() if provider == "gemini" else []
        for fallback in chain:
            print(f"[llm] {provider} rate-limited — trying fallback: {fallback}")
            try:
                result = _with_provider(fallback, _oai_generate, prompt)
                if result:
                    return _strip_markdown_fences(result)
            except Exception as fe:
                print(f"[llm] fallback {fallback} failed: {fe}")
        return str(e)  # return friendly message if all fallbacks fail


# =====================================================================
# 3-STEP PIPELINE: Extract → Calculate → Generate HTML
# =====================================================================

_EXTRACT_SYSTEM_PROMPT = (
    "You are an expert Data Extractor for knitting patterns. "
    "Output ONLY valid JSON. NO MATH. NO commentary outside the JSON.\n\n"
    "Extract the FULL construction details for ONE SPECIFIC SIZE chosen by the user.\n\n"
    "JSON SCHEMA:\n"
    "{\n"
    '  "pattern_name": "string",\n'
    '  "original_gauge": {"stitches_per_10cm": number, "rows_per_10cm": number},\n'
    '  "chosen_size": "string",\n'
    '  "needle_mm": number,\n'
    '  "yarn": "string",\n'
    '  "sections": [\n'
    "    {\n"
    '      "piece": "string (e.g. Back, Front, Left Front, Sleeve, Collar, Yoke)",\n'
    '      "section_name": "string (e.g. Ribbing, Stockinette body, Armhole shaping, Saddle shoulder)",\n'
    '      "cast_on_or_start_sts": number,\n'
    '      "end_sts": number,\n'
    '      "rows_or_length": "string (e.g. \'24 rows\' or \'43 cm\' or \'until piece measures 43 cm\')",\n'
    '      "stitch_pattern": "string (e.g. k1p1 rib, stockinette, pattern A.1, garter stitch)",\n'
    '      "shaping": "string — FULL shaping instructions copied from pattern, e.g. \'Inc 1 st each side every 2nd row 5 times\' or \'Bind off 4 sts at beg of next 2 rows, then dec 1 st each side every 2nd row 3 times\'",\n'
    '      "important_notes": "string — any special technique, stitch markers, short rows, pick up instructions etc."\n'
    "    }\n"
    "  ]\n"
    "}\n\n"
    "CRITICAL RULES:\n"
    "1. Extract ONLY numbers for the CHOSEN SIZE. If the pattern shows '66-75-78-81 (87-93)' and the user chose M, extract 75.\n"
    "2. DO NOT do any math — extract numbers exactly as written in the pattern for the chosen size.\n"
    "3. The 'shaping' field is THE MOST IMPORTANT — copy the shaping instructions verbatim from the pattern "
    "(translated to the size picked). Include increase/decrease methods, frequency, and counts.\n"
    "4. For multi-piece garments, create sections for ALL pieces in construction order.\n"
    "5. Include EVERY section: cast-on, ribbing, main body, shaping (armholes, neckline, shoulders), "
    "sleeves, collar/neckband, finishing.\n"
    "6. If the pattern references a chart or stitch pattern (e.g. A.1, A.2), describe what it means in 'stitch_pattern'.\n"
    "7. 'cast_on_or_start_sts' = stitches at the START of this section. 'end_sts' = stitches at the END.\n"
)

_GENERATE_HTML_SYSTEM_PROMPT = (
    "You are a professional knitting instructor writing detailed guides in Polish.\n\n"
    "You receive pre-calculated JSON with all stitch counts already adjusted. "
    "Your job is to write a COMPLETE, DETAILED, step-by-step knitting instruction in clean HTML.\n\n"
    "CRITICAL RULES:\n"
    "1. Use stitch counts EXACTLY as given in the JSON — DO NOT recalculate anything.\n"
    "2. Write REAL knitting instructions: explain what stitches to use, how to shape, where to place markers, etc.\n"
    "3. For each section, include:\n"
    "   - How many stitches to cast on or start with\n"
    "   - What stitch pattern to work (e.g. 'Przerabiaj ściągaczem 1×1: *1 oczko prawe, 1 oczko lewe*')\n"
    "   - FULL shaping details: 'Dodaj 1 oczko z każdej strony co 2 rząd, 5 razy'\n"
    "   - How long to work (rows or cm)\n"
    "   - Stitch count after each shaping step\n"
    "4. Organize by garment pieces: use <h3> for each piece (Tył, Przód, Rękawy, etc.)\n"
    "5. Use <h4> for sub-sections (Ściągacz, Korpus, Kształtowanie pach, etc.)\n"
    "6. Use <p> for instruction paragraphs, <strong> for stitch counts and key measurements.\n"
    "7. Include materials section at the top (yarn, needles, gauge).\n"
    "8. Include finishing section at the end (assembly, seaming, blocking).\n"
    "9. Output ONLY clean HTML. No markdown, no code fences. Start with <h3>.\n"
    "10. Translate all terms to Polish (cast on = nabierz, bind off = zamknij, knit = prawe, purl = lewe, "
    "increase = dodaj/zwiększ, decrease = ubierz/zmniejsz, stockinette = gładki, rib = ściągacz).\n"
    "11. If 'original_stitches' is present in a section, you may mention the adjustment: "
    "'(oryginalnie X oczek, po przeliczeniu Y oczek)' for transparency.\n"
)


def _llm_call_with_fallback(messages: list[dict], *, json_mode: bool = False) -> str:
    """
    Make an LLM call using the configured provider with automatic fallback.
    Returns the raw text response.
    """
    provider = LLM_PROVIDER

    def _do_call(prov: str) -> str:
        if prov == "gemini":
            # Merge system + user messages into a single prompt for Gemini
            parts = []
            for m in messages:
                role = m.get("role", "")
                if role == "system":
                    parts.append(f"[SYSTEM INSTRUCTIONS]\n{m['content']}\n")
                else:
                    parts.append(m["content"])
            combined = "\n".join(parts)
            return _gemini_generate(combined)
        client = _oai_client()
        model = _oai_model()
        print(f"[llm] _do_call provider={prov} model={model}")
        kwargs: dict = dict(
            model=model,
            messages=messages,
            temperature=0.1,
        )
        if json_mode and prov == "groq":
            kwargs["response_format"] = {"type": "json_object"}
        if prov == "ollama":
            kwargs["max_tokens"] = 4096
            kwargs["extra_body"] = {"num_ctx": 8192}
        resp = client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""

    try:
        return _do_call(provider)
    except (LLMRateLimitError, Exception) as e:
        chain = _fallback_chain() if provider == "gemini" else _fallback_chain()
        for fallback in chain:
            if fallback == provider:
                continue
            print(f"[llm] {provider} failed — trying fallback: {fallback}")
            try:
                result = _with_provider(fallback, _do_call, fallback)
                if result:
                    return result
            except Exception as fe:
                print(f"[llm] fallback {fallback} failed: {fe}")
        raise RuntimeError(f"All LLM providers failed. Last error: {e}") from e


def extract_pattern_data_via_llm(raw_text: str, target_size: str) -> dict:
    """
    STEP 1: Use LLM to extract structured milestone data from raw pattern text.
    The LLM extracts numbers only — NO math.
    """
    print(f"[pipeline] Step 1: Extract milestones for size '{target_size}'")

    user_msg = (
        f"Extract data for size: {target_size}\n\n"
        f"PATTERN TEXT:\n{raw_text}"
    )
    messages = [
        {"role": "system", "content": _EXTRACT_SYSTEM_PROMPT},
        {"role": "user", "content": user_msg},
    ]

    raw = _llm_call_with_fallback(messages, json_mode=True)
    raw = _extract_json(raw)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"[pipeline] Step 1 JSON parse error: {e}")
        print(f"[pipeline] Raw response (first 500 chars): {raw[:500]}")
        raise ValueError(f"LLM returned invalid JSON in Step 1: {e}") from e

    # Validate expected structure
    if "sections" not in data or not isinstance(data["sections"], list):
        # Check for legacy 'milestones' format too
        if "milestones" in data and isinstance(data["milestones"], list):
            print("[pipeline] Step 1: Got legacy 'milestones' format, converting to 'sections'")
            data["sections"] = [
                {
                    "piece": m.get("step_name", "").split(":")[0].strip() if ":" in m.get("step_name", "") else "Main",
                    "section_name": m.get("step_name", "").split(":", 1)[-1].strip() if ":" in m.get("step_name", "") else m.get("step_name", ""),
                    "cast_on_or_start_sts": m.get("stitches_on_needle", 0),
                    "end_sts": m.get("stitches_on_needle", 0),
                    "rows_or_length": f"{m.get('rows', 0)} rows" if m.get("rows") else "",
                    "stitch_pattern": "",
                    "shaping": m.get("description", ""),
                    "important_notes": "",
                }
                for m in data["milestones"]
            ]
        else:
            raise ValueError("LLM response missing 'sections' array")
    if "original_gauge" not in data:
        raise ValueError("LLM response missing 'original_gauge'")

    print(f"[pipeline] Step 1 OK: {len(data['sections'])} sections extracted")
    return data


def generate_html_instruction(calculated_json: dict) -> str:
    """
    STEP 3: Use LLM to generate a Polish HTML instruction from pre-calculated JSON.
    The LLM formats only — NO math.
    """
    print(f"[pipeline] Step 3: Generate HTML instruction")

    user_msg = (
        "Generate a knitting instruction in Polish based on this data. "
        "Use the numbers EXACTLY as provided — do not recalculate.\n\n"
        f"```json\n{json.dumps(calculated_json, ensure_ascii=False, indent=2)}\n```"
    )
    messages = [
        {"role": "system", "content": _GENERATE_HTML_SYSTEM_PROMPT},
        {"role": "user", "content": user_msg},
    ]

    raw = _llm_call_with_fallback(messages, json_mode=False)
    result = _strip_markdown_fences(raw)
    print(f"[pipeline] Step 3 OK: {len(result)} chars of HTML")
    return result
