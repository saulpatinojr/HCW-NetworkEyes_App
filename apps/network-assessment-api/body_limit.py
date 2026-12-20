"""A cap on the size of a request body (TODO.md T-717).

Without it the API read and parsed whatever a caller sent, however large, before
any handler could look at it: a 5 MB authenticated JSON body to ``POST /chat/{id}``
was parsed in full and only then cut down to ``MAX_MESSAGE_CHARS``. Only the edge
or load balancer in front of the API bounded a body, and the API cannot rely on
what sits in front of it.

``RequestBodyLimitMiddleware`` answers ``413`` with the API's usual error body,
``{"detail": "..."}``, in two cases:

- the request declares a ``Content-Length`` above the limit: it is refused before
  a single byte of the body is read;
- the request sends its body without a length (chunked) or sends more than it
  declared: the body is read up to the limit, and refused as soon as it passes it.

A body within the limit is read once (at most ``max_bytes`` held in memory) and
handed to the application unchanged. No route of this API takes an upload; the
largest legitimate body is a chat history, which the handler cuts to the last
``MAX_MESSAGES`` messages of ``MAX_MESSAGE_CHARS`` characters each (about 120,000
characters), far below the limit.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

from starlette.requests import ClientDisconnect

from network_assessment.api_status import Outcome, status_for

Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]

# The largest request body the API accepts, in bytes (1 MiB).
MAX_REQUEST_BODY_BYTES = 1024 * 1024


def too_large_detail(max_bytes: int) -> str:
    """The sentence a caller (and, through the web tier, the user) is shown."""
    return (
        f"The request is too large: this API accepts a request body of at most {max_bytes} bytes."
    )


class RequestBodyLimitMiddleware:
    """Refuse a request whose body is larger than ``max_bytes`` with ``413``."""

    def __init__(self, app: ASGIApp, max_bytes: int = MAX_REQUEST_BODY_BYTES) -> None:
        if max_bytes <= 0:
            raise ValueError("max_bytes must be a positive number of bytes")
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        declared = _declared_length(scope)
        if declared is not None and declared > self.max_bytes:
            await self._refuse(send)
            return

        chunks: list[bytes] = []
        received = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                # The caller went away before the body was complete: there is
                # nobody to answer and nothing for the application to do. Raise
                # what Starlette raises when a request read meets a disconnect, so
                # an outer BaseHTTPMiddleware sees a disconnect, not a missing
                # response (which it would log and answer with a 500).
                raise ClientDisconnect()
            body = message.get("body", b"")
            received += len(body)
            if received > self.max_bytes:
                await self._refuse(send)
                return
            chunks.append(body)
            if not message.get("more_body", False):
                break

        replayed = False

        async def replay() -> Message:
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
            # After the body, the only thing left to wait for is the disconnect.
            return await receive()

        await self.app(scope, replay, send)

    async def _refuse(self, send: Send) -> None:
        payload = json.dumps({"detail": too_large_detail(self.max_bytes)}).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status_for(Outcome.PAYLOAD_TOO_LARGE),
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(payload)).encode("latin-1")),
                    (b"connection", b"close"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": payload, "more_body": False})


def _declared_length(scope: Scope) -> int | None:
    """The request's ``Content-Length`` as a number, or None when absent or unreadable.

    An unreadable value is left to the counting path (and to the server, which
    refuses a malformed length itself); it never lets a body past the limit.
    """
    for name, value in scope.get("headers", []):
        if name.lower() == b"content-length":
            try:
                length = int(value.decode("latin-1").strip())
            except ValueError:
                return None
            return length if length >= 0 else None
    return None
