"""
FastAPI Server Entrypoint.
Sets up CORS, error handling, startup initialization, and routing.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router

app = FastAPI(
    title="BondLens — Fixed-Income Relative-Value & Mispricing Intelligence Platform API",
    description="Production-grade institutional fixed income relative value analytics, peer selection, curve fitting, and risk stress-testing engine.",
    version="2.0.0"
)

# Allow CORS for local Vite dev server and institutional web portals
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.on_event("startup")
def _warm_up():
    # Build the bond universe and models in the background after the port is open.
    import threading
    from api.service import PlatformAnalyticsService
    threading.Thread(target=PlatformAnalyticsService.get_instance, daemon=True).start()


@app.get("/health")
def health():
    return {"status": "HEALTHY", "service": "BondLens"}


# Serve the built React app from the same service (one deploy, one URL).
import os
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

_DIST = Path(os.environ.get("FRONTEND_DIST", Path(__file__).resolve().parents[2] / "frontend" / "dist"))

if _DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = _DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_DIST / "index.html")
else:
    @app.get("/")
    def root():
        return {"service": "BondLens API", "status": "ok", "version": "2.0", "docs": "/docs"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
