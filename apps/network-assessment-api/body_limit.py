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
  declared: the bytes are counted as the application reads them, and the read
  that passes the limit raises ``RequestBodyTooLarge``.

Nothing is buffered here: each piece of the body goes straight to the application
as it arrives, so the memory a request holds does not depend on this middleware,
and a route that never reads its body (``/health``, ``/ready``) never waits for
one. ``RequestBodyTooLarge`` is an ``HTTPException`` (413), so FastAPI re-raises it
from its own body parsing and answers ``{"detail": "..."}``; an application that
lets it escape is answered here, as long as it has not started a response. No route of this API takes an upload; the
largest legitimate body is a chat history, which the handler cuts to the last
``MAX_MESSAGES`` messages of ``MAX_MESSAGE_CHARS`` characters each (about 120,000
characters), far below the limit.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

from starlette.exceptions import HTTPException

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


class RequestBodyTooLarge(HTTPException):
    """Raised by the counting ``receive`` when the body passes the limit."""

    def __init__(self, max_bytes: int) -> None:
        super().__init__(
            status_code=status_for(Outcome.PAYLOAD_TOO_LARGE), detail=too_large_detail(max_bytes)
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

        received = 0
        response_started = False

        async def counted_receive() -> Message:
            # One running total per request, whatever the size of each piece:
            # nothing is kept here, each piece goes straight to the application.
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise RequestBodyTooLarge(self.max_bytes)
            return message

        async def tracked_send(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, counted_receive, tracked_send)
        except RequestBodyTooLarge:
            if response_started:
                raise
            await self._refuse(send)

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
