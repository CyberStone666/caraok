from __future__ import annotations

import base64
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BIN_DIR = REPO_ROOT / "bin"
VENV_BIN = Path(sys.executable).parent
COOKIES_FILE = REPO_ROOT / ".yt-cookies.txt"
USQUE_BIN = BIN_DIR / "usque"
USQUE_CFG = REPO_ROOT / ".usque-config.json"
USQUE_LOG = REPO_ROOT / ".usque.log"
USQUE_PORT = 40001

for directory in (REPO_ROOT / "data", REPO_ROOT / "media", REPO_ROOT / ".ytdl-cache", BIN_DIR):
    directory.mkdir(parents=True, exist_ok=True)

FFMPEG_SHIM = BIN_DIR / "ffmpeg"
FFMPEG_SHIM.write_text(
    "#!/usr/bin/env bash\n"
    "set -e\n"
    "in=\"\"\n"
    "out=\"\"\n"
    "args=(\"$@\")\n"
    "for ((i=0; i<${#args[@]}; i++)); do\n"
    "  if [ \"${args[$i]}\" = \"-i\" ]; then in=\"${args[$((i+1))]}\"; fi\n"
    "done\n"
    "out=\"${args[${#args[@]}-1]}\"\n"
    "cp -f \"$in\" \"$out\"\n",
    encoding="utf-8",
)
FFMPEG_SHIM.chmod(0o755)
os.environ["PATH"] = f"{BIN_DIR}:{VENV_BIN}:{os.environ.get('PATH', '/usr/local/bin:/usr/bin:/bin')}"


def _start_warp_proxy() -> None:
    if not USQUE_BIN.is_file() or os.getenv("YTDLP_PROXY"):
        return
    log = open(USQUE_LOG, "ab")
    try:
        if not USQUE_CFG.is_file():
            result = subprocess.run(
                [str(USQUE_BIN), "-c", str(USQUE_CFG), "register"],
                input=b"y\n",
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=60,
            )
            log.write(result.stdout or b"")
            log.flush()
            ok = False
            if result.returncode != 0 or not USQUE_CFG.is_file():
                print("ALTARE_WARP register failed", result.returncode, (result.stdout or b"").decode("utf-8", "replace")[-800:], flush=True)
                return
        subprocess.Popen(
            [str(USQUE_BIN), "-c", str(USQUE_CFG), "socks", "-b", "127.0.0.1", "-p", str(USQUE_PORT)],
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
        ok = False
        for _ in range(40):
            try:
                with socket.create_connection(("127.0.0.1", USQUE_PORT), timeout=0.5):
                    ok = True
                    break
            except OSError:
                time.sleep(0.25)
        if ok:
            os.environ.setdefault("YTDLP_PROXY", f"socks5h://127.0.0.1:{USQUE_PORT}")
            print("ALTARE_WARP started", flush=True)
        else:
            print("ALTARE_WARP port not ready", flush=True)
    except Exception as exc:  # noqa: BLE001
        print("ALTARE_WARP error", repr(exc), flush=True)


_start_warp_proxy()
print("ALTARE_DIAG", sys.executable, str(VENV_BIN), sorted(p.name for p in BIN_DIR.iterdir()), flush=True)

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
        sys.executable, "-m", "yt_dlp",
        "--no-remote-components",
        "--js-runtimes", "deno",
        "--cookies", str(cookies_path),
        "--cache-dir", str(settings.ytdl_cache),
        "--no-playlist",
        "-f", "bestaudio[ext=m4a]",
        "-o", str(settings.media_dir / f"{job.file_stem}.%(ext)s"),
    ]
    yt_client = os.getenv("YTDLP_YT_CLIENT", "").strip()
    if yt_client:
        command += ["--extractor-args", f"youtube:player_client={yt_client}"]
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
