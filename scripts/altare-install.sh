#!/usr/bin/env bash
set -euo pipefail

pip install --retries 10 --timeout 60 -r backend/requirements.txt -r backend/requirements-download.txt

if ! python -c 'import imageio_ffmpeg' >/dev/null 2>&1; then
  ok=0
  for attempt in 1 2 3 4 5; do
    if pip install --retries 20 --timeout 120 --resume-retries 10 imageio-ffmpeg; then
      ok=1
      break
    fi
    sleep 5
  done
  if [ "$ok" != "1" ]; then
    echo "failed to install imageio-ffmpeg" >&2
    exit 1
  fi
fi
python -c 'import imageio_ffmpeg'

mkdir -p bin
case "$(uname -m)" in
  x86_64|amd64) DENO_ARCH=x86_64 ;;
  aarch64|arm64) DENO_ARCH=aarch64 ;;
  *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac
if [ ! -x bin/deno ]; then
  curl -fsSL --retry 8 --retry-all-errors -o /tmp/deno.zip "https://github.com/denoland/deno/releases/download/v2.9.8/deno-${DENO_ARCH}-unknown-linux-gnu.zip"
  python -m zipfile -e /tmp/deno.zip bin/
  chmod +x bin/deno
fi
FFMPEG_BIN="$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')"
ln -sf "$FFMPEG_BIN" bin/ffmpeg
