# Knitting Helper

A personal knitting project manager with AI-powered pattern adaptation. Upload a knitting pattern (PDF or text), configure your gauge and yarn, and get a step-by-step instruction recalculated for your materials — all in Polish.

## Features

- **Projects** — 4-step wizard: upload pattern → AI parses it → configure gauge & yarn → generate adapted instruction
- **3-step AI pipeline** — (1) LLM extracts structured data, (2) Python recalculates stitch counts with power-0.7 formula, (3) LLM formats Polish HTML instruction
- **Hat template** — deterministic (no LLM) instruction generator for hats with precise decrease rounds
- **Yarn sufficiency check** — compares required vs available yarn in **meters** (not grams) for accurate cross-yarn comparison
- **Stash management** — track yarn inventory with total meterage
- **Yarn catalogue** — 229 yarns from 40 brands (bulk-imported from Ravelry)
- **Needles & cables** — manage needles and interchangeable cables
- **Quick calculator** — stitch/row converter with proportional scaling

## Architecture

```
kh/
├── backend/              FastAPI + SQLite (Python 3.12)
│   ├── main.py           app entry, CORS, 7 routers
│   ├── database.py       SQLite layer, migrations, yarn check
│   ├── calculator.py     pure-math engine, 3-step pipeline Step 2
│   ├── llm_parser.py     multi-provider LLM (Gemini → Groq → Ollama)
│   ├── routers/          API endpoints (projects, stash, yarns, needles, cables, calculator, ai)
│   ├── scripts/          utility scripts (Ravelry importer)
│   └── tests/            pytest suite (53 tests)
├── frontend/             Next.js 16 + React 19 + shadcn/ui + Tailwind 4
│   ├── app/              pages (projekty, stash, katalog, druty, kalkulator)
│   ├── components/       sidebar, shadcn/ui components
│   ├── lib/              API client, gauge table, utils
│   └── __tests__/        Vitest suite (14 tests)
├── start.sh              one-command launcher for both servers
└── .github/workflows/    CI pipeline (GitHub Actions)
```

## Quick start

### 1. Clone & configure

```bash
git clone <repo-url> && cd kh

# Backend env
cp backend/.env.example backend/.env
# Edit backend/.env — set at minimum: GEMINI_API_KEY

# Frontend env
cp frontend/.env.local.example frontend/.env.local
```

### 2. Run everything

```bash
./start.sh
```

This activates the Python venv, starts both servers, and stops them on Ctrl+C.

- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **Swagger docs:** http://localhost:8000/docs

### Manual startup

```bash
# Backend
cd backend
python3 -m venv ../venv && source ../venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

## Environment variables

### `backend/.env`

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | **yes** | Google Gemini API key ([get one](https://aistudio.google.com/app/apikey)) |
| `LLM_PROVIDER` | no | `gemini` (default), `groq`, or `ollama` |
| `GEMINI_MODEL` | no | Default: `gemini-2.5-flash` |
| `GROQ_API_KEY` | no | Groq API key (fallback provider) |
| `GROQ_MODEL` | no | Default: `llama-3.3-70b-versatile` |
| `OLLAMA_BASE_URL` | no | Default: `http://localhost:11434/v1` |
| `OLLAMA_MODEL` | no | Default: `gemma2:9b` |
| `RAVELRY_USER` | no | Ravelry Basic Auth username (for yarn import) |
| `RAVELRY_PASS` | no | Ravelry Basic Auth password |

### `frontend/.env.local`

| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend URL |

## LLM fallback chain

The app tries providers in order: **Gemini → Groq → Ollama**. If the primary fails, it automatically falls back to the next. The golden rule: LLMs handle natural language only — all math is done in deterministic Python code.

## Database

SQLite (`knitting_helper.db`) is created automatically on first backend start. Tables:

| Table | Description |
|---|---|
| `yarns` | Yarn catalogue (name, brand, weight, length, gauge) |
| `stash` | User's yarn inventory (skeins per colorway) |
| `needles` | Needles with cable type and length |
| `cables` | Interchangeable needle cables |
| `projects` | Knitting projects with pattern data, calculations, and generated instructions |

## Ravelry yarn import

Bulk-import yarns from the Ravelry API:

```bash
python backend/scripts/ingest_ravelry.py
```

Requires `RAVELRY_USER` and `RAVELRY_PASS` in the root `.env` file.

## Testing

```bash
# Backend (53 tests — calculator, database, API)
cd backend && python -m pytest tests/ -v

# Frontend (14 tests — utils, gauge table, API client)
cd frontend && npm test
```

## CI

GitHub Actions runs on every push/PR to `main`:
- **Backend job:** Python 3.12, install deps, run pytest
- **Frontend job:** Node 20, install deps, lint, test, build

## Requirements

- Python 3.12+
- Node.js 20+
- Google Gemini API key (free tier or pay-as-you-go)

## License

Private project — not licensed for redistribution.
