#!/usr/bin/env bash
set -euo pipefail

pip install -r backend/requirements.txt -r backend/requirements-download.txt imageio-ffmpeg

mkdir -p bin
case "$(uname -m)" in
  x86_64|amd64) DENO_ARCH=x86_64 ;;
  aarch64|arm64) DENO_ARCH=aarch64 ;;
  *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac
if [ ! -x bin/deno ]; then
  curl -fsSL -o /tmp/deno.zip "https://github.com/denoland/deno/releases/download/v2.9.8/deno-${DENO_ARCH}-unknown-linux-gnu.zip"
  python -m zipfile -e /tmp/deno.zip bin/
  chmod +x bin/deno
fi
FFMPEG_BIN="$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')"
ln -sf "$FFMPEG_BIN" bin/ffmpeg
