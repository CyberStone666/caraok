"""Shared Origin checks for cookie-authenticated write routes."""

from __future__ import annotations

import os
from urllib.parse import urlsplit

from fastapi import HTTPException, Request


def _allowed_netlocs(request: Request) -> set[str]:
    allowed: set[str] = set()
    host = request.headers.get("host", "").lower().strip()
    if host:
        allowed.add(host)
    forwarded = request.headers.get("x-forwarded-host", "")
    for part in forwarded.split(","):
        if part.strip():
            allowed.add(part.strip().lower())
    configured = os.getenv("TRUSTED_ORIGINS", "")
    for item in configured.split(","):
        item = item.strip()
        if not item:
            continue
        if "://" in item:
            parsed_item = urlsplit(item)
            if parsed_item.netloc:
                allowed.add(parsed_item.netloc.lower())
        else:
            allowed.add(item.rstrip("/").lower())
    return allowed


def ensure_same_origin(request: Request) -> None:
    """Reject cross-origin and malformed Origin headers with 403, never 500."""
    origin = request.headers.get("origin")
    if not origin:
        return
    try:
        parsed = urlsplit(origin)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail="Invalid request origin") from exc
    if parsed.scheme not in {"http", "https"} or parsed.netloc.lower() not in _allowed_netlocs(request):
        raise HTTPException(status_code=403, detail="Cross-origin request rejected")
