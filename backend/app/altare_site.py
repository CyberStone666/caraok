from __future__ import annotations

import base64
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BIN_DIR = REPO_ROOT / "bin"
VENV_BIN = Path(sys.executable).resolve().parent
COOKIES_FILE = REPO_ROOT / ".yt-cookies.txt"

for directory in (REPO_ROOT / "data", REPO_ROOT / "media", REPO_ROOT / ".ytdl-cache"):
    directory.mkdir(parents=True, exist_ok=True)

if BIN_DIR.is_dir():
    os.environ["PATH"] = f"{BIN_DIR}:{os.environ.get('PATH', '/usr/local/bin:/usr/bin:/bin')}"

cookies_text = os.getenv("YTDLP_COOKIES_TEXT", "")
if not cookies_text and os.getenv("YTDLP_COOKIES_B64"):
    cookies_text = base64.b64decode(os.getenv("YTDLP_COOKIES_B64", "")).decode("utf-8", "replace")
if cookies_text and not os.getenv("YTDLP_COOKIES"):
    COOKIES_FILE.write_text(cookies_text, encoding="utf-8")
    try:
        COOKIES_FILE.chmod(0o600)
    except OSError:
        pass
    os.environ["YTDLP_COOKIES"] = str(COOKIES_FILE)

from fastapi import HTTPException
from fastapi.responses import FileResponse

from .main import app as api_app
from .admin import DownloadManager

_orig_subprocess_env = DownloadManager._subprocess_env


def _altare_subprocess_env(settings):
    env = _orig_subprocess_env(settings)
    env["PATH"] = f"{BIN_DIR}:{VENV_BIN}:{env['PATH']}"
    return env


DownloadManager._subprocess_env = staticmethod(_altare_subprocess_env)


@staticmethod
def _altare_build_command(settings, job, cookies_path):
    command = [
        "yt-dlp",
        "--no-remote-components",
        "--js-runtimes", "deno",
        "--cookies", str(cookies_path),
        "--cache-dir", str(settings.ytdl_cache),
        "--no-playlist",
        "-f", "bestaudio[ext=m4a]",
        "-o", str(settings.media_dir / f"{job.file_stem}.%(ext)s"),
    ]
    if settings.ytdl_pot_url:
        command += ["--extractor-args", f"youtubepot-bgutilhttp:base_url={settings.ytdl_pot_url}"]
    command.append(job.youtube_url)
    return command


DownloadManager._build_command = _altare_build_command

FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", str(REPO_ROOT / "frontend" / "dist"))).resolve()
INDEX_FILE = FRONTEND_DIST / "index.html"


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
