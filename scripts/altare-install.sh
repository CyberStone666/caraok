#!/usr/bin/env bash
set -euo pipefail

pip install --no-cache-dir --retries 10 --timeout 60 -r backend/requirements.txt -r backend/requirements-download.txt

mkdir -p bin .build-tmp
case "$(uname -m)" in
  x86_64|amd64) DENO_ARCH=x86_64; USQUE_ARCH=amd64 ;;
  aarch64|arm64) DENO_ARCH=aarch64; USQUE_ARCH=arm64 ;;
  *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac
if [ ! -x bin/deno ]; then
  curl -fsSL --retry 8 --retry-all-errors -o .build-tmp/deno.zip "https://github.com/denoland/deno/releases/download/v2.9.8/deno-${DENO_ARCH}-unknown-linux-gnu.zip"
  python -m zipfile -e .build-tmp/deno.zip bin/
  chmod +x bin/deno
  rm -f .build-tmp/deno.zip
fi
if [ ! -x bin/usque ]; then
  curl -fsSL --retry 8 --retry-all-errors -o .build-tmp/usque.zip "https://github.com/Diniboy1123/usque/releases/download/v5.0.0/usque_5.0.0_linux_${USQUE_ARCH}.zip"
  python -m zipfile -e .build-tmp/usque.zip bin/
  chmod +x bin/usque
  rm -f .build-tmp/usque.zip
fi
