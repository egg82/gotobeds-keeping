"""Writes only from this site. The session cookie is SameSite=Lax, which already keeps a cross-site POST from carrying
it; this is the second lock: a POST or DELETE under /api/ must carry an `Origin` that is https and names the host the
request came to (the gateway keeps the Host the browser sent). The site is served only over https, so a page on its
host over plain http is a network attacker's. A write with no Origin is refused: browsers send one on every write."""

import json
from typing import Any
from urllib.parse import urlsplit

WRITES = {"POST", "PUT", "PATCH", "DELETE"}
PREFIX = "/api/"


def origin_ok(headers: dict[str, str]) -> bool:
    try:
        parts = urlsplit(headers.get("origin", ""))
    except ValueError:
        return False
    return parts.scheme == "https" and bool(parts.netloc) and parts.netloc.lower() == headers.get("host", "").lower()


class OriginCheck:
    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] == "http" and scope["method"] in WRITES and str(scope["path"]).startswith(PREFIX):
            headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
            if not origin_ok(headers):
                body = json.dumps({"error": "origin"}).encode()
                await send({"type": "http.response.start", "status": 403,
                            "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()),
                                        (b"cache-control", b"no-store")]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)
