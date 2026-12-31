"""Protection that applies to every request, whatever the endpoint."""

from urllib.parse import urlsplit

from fastapi import HTTPException
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers, MutableHeaders

from app.core.config import DEVELOPMENT, MAX_BODY_BYTES

# Only files from our own server may run or load. If someone ever got a <script>
# into the page, the browser would refuse to run it.
CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'self'",
        "img-src 'self' data:",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'self'",
        "frame-ancestors 'none'",  # nobody can put this site inside theirs
    ]
)

HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}
if not DEVELOPMENT:
    HEADERS["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
    HEADERS["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def comes_from_another_site(headers: Headers) -> bool:
    """Browsers say where a request started, and pages can't fake these headers."""
    if headers.get("sec-fetch-site", "same-origin") != "same-origin":
        return True
    origin = headers.get("origin")
    return origin is not None and urlsplit(origin).netloc != headers.get("host")


class SecurityMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        headers = Headers(scope=scope)
        received = 0

        async def limited_receive():
            # Count what really arrives, because Content-Length can be left out.
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > MAX_BODY_BYTES:
                raise HTTPException(413, "That file is too large.")
            return message

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                response_headers = MutableHeaders(scope=message)
                response_headers.update(HEADERS)
                if scope["path"].startswith("/api"):
                    response_headers["Cache-Control"] = "no-store"
            await send(message)

        app = self.app
        length = headers.get("content-length", "0")
        if scope["method"] not in SAFE_METHODS and comes_from_another_site(headers):
            app = JSONResponse({"detail": "Request blocked."}, 403)
        elif not length.isdigit() or int(length) > MAX_BODY_BYTES:
            app = JSONResponse({"detail": "That file is too large."}, 413)
        await app(scope, limited_receive, send_with_headers)
