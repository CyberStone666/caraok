from __future__ import annotations

import os
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse

from .main import app as api_app

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", str(REPO_ROOT / "frontend" / "dist"))).resolve()
INDEX_FILE = FRONTEND_DIST / "index.html"

for directory in (REPO_ROOT / "data", REPO_ROOT / "media", REPO_ROOT / ".ytdl-cache"):
    directory.mkdir(parents=True, exist_ok=True)


if INDEX_FILE.is_file():

    @api_app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str) -> FileResponse:
        normalized = full_path.strip("/")
        if normalized == "api" or normalized.startswith("api/") or normalized == "media" or normalized.startswith("media/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (FRONTEND_DIST / normalized).resolve()
        if normalized and candidate.is_file() and FRONTEND_DIST in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(INDEX_FILE)


app = api_app
