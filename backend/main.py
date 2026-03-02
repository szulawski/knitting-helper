from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import projects, stash, yarns, needles, cables, calculator, ai

app = FastAPI(title="Knitting Helper API", version="1.0.0")

# Allow requests from the Next.js dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
app.include_router(stash.router, prefix="/api/stash", tags=["stash"])
app.include_router(yarns.router, prefix="/api/yarns", tags=["yarns"])
app.include_router(needles.router, prefix="/api/needles", tags=["needles"])
app.include_router(cables.router, prefix="/api/cables", tags=["cables"])
app.include_router(calculator.router, prefix="/api/calculator", tags=["calculator"])
app.include_router(ai.router, prefix="/api/ai", tags=["ai"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
