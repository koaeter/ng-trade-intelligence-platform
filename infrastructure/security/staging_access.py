"""Password protection for non-production staging deployments."""

from __future__ import annotations

import base64
import binascii
import hmac
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.responses import Response


def install_staging_access(
    app: FastAPI,
    *,
    username: str | None,
    password: str | None,
) -> None:
    """Protect every route except the platform health probe with HTTP Basic Auth.

    Render terminates TLS before forwarding requests to the service. Credentials
    are supplied only through the deployment secret store, never source control.
    """
    if not username or not password:
        raise RuntimeError(
            "STAGING_BASIC_AUTH_USERNAME and STAGING_BASIC_AUTH_PASSWORD "
            "are required when APP_ENV=staging"
        )
    if ":" in username:
        raise RuntimeError("STAGING_BASIC_AUTH_USERNAME must not contain ':'")

    expected_username = username.encode("utf-8")
    expected_password = password.encode("utf-8")

    @app.middleware("http")
    async def require_staging_credentials(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if request.url.path == "/health" and request.method in {"GET", "HEAD"}:
            return await call_next(request)

        authorization = request.headers.get("authorization", "")
        supplied_username = b""
        supplied_password = b""
        valid_header = authorization.startswith("Basic ")
        if valid_header:
            try:
                decoded = base64.b64decode(
                    authorization[6:].strip(),
                    validate=True,
                ).decode("utf-8")
                supplied_username_text, separator, supplied_password_text = (
                    decoded.partition(":")
                )
                valid_header = bool(separator)
                supplied_username = supplied_username_text.encode("utf-8")
                supplied_password = supplied_password_text.encode("utf-8")
            except (binascii.Error, UnicodeDecodeError, ValueError):
                valid_header = False

        username_matches = hmac.compare_digest(
            supplied_username, expected_username
        )
        password_matches = hmac.compare_digest(
            supplied_password, expected_password
        )
        if not (valid_header and username_matches and password_matches):
            return Response(
                content="Staging access requires valid credentials.",
                status_code=401,
                headers={
                    "WWW-Authenticate": 'Basic realm="Trade Intelligence Staging", charset="UTF-8"',
                    "Cache-Control": "no-store",
                },
                media_type="text/plain",
            )

        return await call_next(request)
