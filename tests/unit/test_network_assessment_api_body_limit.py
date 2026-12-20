"""The request-body cap (T-717) and the threadpool handlers (T-705) of network-assessment-api.

Two groups of tests:

* ``RequestBodyLimitMiddleware`` driven directly as an ASGI app, so the declared
  length, the chunked (no length) body and the replay of an accepted body are each
  checked byte for byte, and then through the real FastAPI app with ``TestClient``.
* The three discovery handlers that make blocking SDK and database calls are plain
  ``def`` and run off the event loop: a fake SDK client records whether an event loop
  is running in the thread that calls it.
"""

from __future__ import annotations

import asyncio
import importlib.util
import inspect
import sys
import types

import pytest

from tests.unit.test_network_assessment_api_error_paths import _SKIP_REASON, _load_api_module

pytestmark = pytest.mark.skipif(
    _SKIP_REASON is not None,
    reason=f"network-assessment-api TestClient tests require the API deps: {_SKIP_REASON}",
)


@pytest.fixture(scope="module")
def api_main() -> types.ModuleType:
    return _load_api_module()


@pytest.fixture(scope="module")
def body_limit(api_main: types.ModuleType) -> types.ModuleType:
    # main.py put its own directory on sys.path, so the module imports by name.
    import body_limit as module

    return module


@pytest.fixture
def client(api_main: types.ModuleType):
    from fastapi.testclient import TestClient

    return TestClient(api_main.app, raise_server_exceptions=False)


# ── The middleware on its own ────────────────────────────────────────────────


def _run(app, scope: dict, messages: list[dict]) -> tuple[list[dict], int]:
    """Drive an ASGI app with the given request messages; return what it sent and
    how many request messages it read."""
    sent: list[dict] = []
    queue = list(messages)
    read = 0

    async def receive() -> dict:
        nonlocal read
        read += 1
        if queue:
            return queue.pop(0)
        return {"type": "http.disconnect"}

    async def send(message: dict) -> None:
        sent.append(message)

    asyncio.run(app(scope, receive, send))
    return sent, read


def _scope(headers: list[tuple[bytes, bytes]] | None = None) -> dict:
    return {"type": "http", "method": "POST", "path": "/x", "headers": headers or []}


class _EchoApp:
    """Answers 200 with the body it read, and remembers that it was called."""

    def __init__(self) -> None:
        self.called = False

    async def __call__(self, scope, receive, send) -> None:
        self.called = True
        body = b""
        while True:
            message = await receive()
            body += message.get("body", b"")
            if not message.get("more_body", False):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": body})


def _status(sent: list[dict]) -> int:
    return next(m["status"] for m in sent if m["type"] == "http.response.start")


def _body(sent: list[dict]) -> bytes:
    return b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")


def test_limit_is_one_mebibyte_and_declared_once(body_limit):
    assert body_limit.MAX_REQUEST_BODY_BYTES == 1024 * 1024


def test_declared_length_over_the_limit_is_refused_before_the_body_is_read(body_limit):
    import json

    inner = _EchoApp()
    mw = body_limit.RequestBodyLimitMiddleware(inner, max_bytes=10)
    sent, read = _run(
        mw,
        _scope([(b"content-length", b"11")]),
        [{"type": "http.request", "body": b"x" * 11, "more_body": False}],
    )
    assert _status(sent) == 413
    assert read == 0
    assert inner.called is False
    assert json.loads(_body(sent)) == {"detail": body_limit.too_large_detail(10)}


def test_chunked_body_over_the_limit_is_refused_while_counting(body_limit):
    inner = _EchoApp()
    mw = body_limit.RequestBodyLimitMiddleware(inner, max_bytes=10)
    chunks = [{"type": "http.request", "body": b"x" * 6, "more_body": True} for _ in range(5)]
    sent, read = _run(mw, _scope(), chunks)
    assert _status(sent) == 413
    assert read == 2  # stopped at the chunk that passed the limit, not at the end
    assert [m["type"] for m in sent].count("http.response.start") == 1  # only the 413


def test_body_longer_than_its_declared_length_is_still_counted(body_limit):
    inner = _EchoApp()
    mw = body_limit.RequestBodyLimitMiddleware(inner, max_bytes=10)
    sent, _ = _run(
        mw,
        _scope([(b"content-length", b"4")]),
        [{"type": "http.request", "body": b"x" * 11, "more_body": False}],
    )
    assert _status(sent) == 413
    assert [m["type"] for m in sent].count("http.response.start") == 1


def test_body_at_the_limit_reaches_the_app_unchanged(body_limit):
    inner = _EchoApp()
    mw = body_limit.RequestBodyLimitMiddleware(inner, max_bytes=10)
    sent, _ = _run(
        mw,
        _scope(),
        [
            {"type": "http.request", "body": b"01234", "more_body": True},
            {"type": "http.request", "body": b"56789", "more_body": False},
        ],
    )
    assert _status(sent) == 200
    assert _body(sent) == b"0123456789"


def test_pieces_reach_the_app_as_they_arrive_without_being_buffered(body_limit):
    """Each piece is handed on as it comes; nothing is collected first (review of #479)."""
    seen: list[bytes] = []

    async def app(scope, receive, send) -> None:
        while True:
            message = await receive()
            seen.append(message.get("body", b""))
            if not message.get("more_body", False):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    mw = body_limit.RequestBodyLimitMiddleware(app, max_bytes=10)
    pieces = [
        {"type": "http.request", "body": bytes([48 + i]), "more_body": i < 9} for i in range(10)
    ]
    sent, _ = _run(mw, _scope(), pieces)
    assert _status(sent) == 200
    assert seen == [bytes([48 + i]) for i in range(10)]


def test_a_route_that_never_reads_its_body_is_answered_without_waiting_for_it(body_limit):
    """/health and /ready skip the bearer check; an unfinished body must not hold them."""

    async def health(scope, receive, send) -> None:
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    mw = body_limit.RequestBodyLimitMiddleware(health, max_bytes=10)
    sent, read = _run(mw, _scope(), [{"type": "http.request", "body": b"x" * 9, "more_body": True}])
    assert _status(sent) == 200
    assert read == 0


def test_a_disconnect_is_handed_to_the_app_unchanged(body_limit):
    """Starlette raises its own ClientDisconnect when a body read meets one."""
    got: list[dict] = []

    async def app(scope, receive, send) -> None:
        got.append(await receive())
        got.append(await receive())

    mw = body_limit.RequestBodyLimitMiddleware(app, max_bytes=10)
    _run(mw, _scope(), [{"type": "http.request", "body": b"ab", "more_body": True}])
    assert got[1] == {"type": "http.disconnect"}


def test_an_overflow_after_the_app_started_its_answer_is_not_answered_twice(body_limit):
    async def app(scope, receive, send) -> None:
        await send({"type": "http.response.start", "status": 200, "headers": []})
        while (await receive()).get("more_body", False):
            pass

    mw = body_limit.RequestBodyLimitMiddleware(app, max_bytes=10)
    with pytest.raises(body_limit.RequestBodyTooLarge):
        _run(mw, _scope(), [{"type": "http.request", "body": b"x" * 6, "more_body": True}] * 2)


def test_non_http_scopes_pass_straight_through(body_limit):
    inner = _EchoApp()
    mw = body_limit.RequestBodyLimitMiddleware(inner, max_bytes=1)
    _run(mw, {"type": "lifespan"}, [{"type": "http.request", "body": b"xyz"}])
    assert inner.called is True


def test_a_zero_limit_is_refused(body_limit):
    with pytest.raises(ValueError):
        body_limit.RequestBodyLimitMiddleware(_EchoApp(), max_bytes=0)


# ── Through the real app ─────────────────────────────────────────────────────


def test_real_app_answers_413_above_the_limit(client, body_limit):
    big = b'{"anything": "' + b"x" * body_limit.MAX_REQUEST_BODY_BYTES + b'"}'
    resp = client.post("/intake", content=big, headers={"Content-Type": "application/json"})
    assert resp.status_code == 413
    assert resp.json() == {"detail": body_limit.too_large_detail(body_limit.MAX_REQUEST_BODY_BYTES)}


def test_real_app_still_serves_a_body_under_the_limit(client):
    # /intake is an honest 501; reaching it proves the body passed the cap intact.
    resp = client.post("/intake", json={"anything": "x" * 100_000})
    assert resp.status_code == 501


def test_real_app_with_a_token_checks_the_token_before_the_body_limit(monkeypatch, api_main):
    """The bearer check is the outer layer (review of #479): no or a wrong token is 401
    even for an oversized body; the right token reaches the 413."""
    import importlib.util

    from fastapi.testclient import TestClient

    shared = "test-shared-token-not-a-secret"
    monkeypatch.setenv("NETWORK_ASSESSMENT_API_TOKEN", shared)
    spec = importlib.util.spec_from_file_location(
        "network_assessment_api_main_with_token", api_main.__file__
    )
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "network_assessment_api_main_with_token", module)
    spec.loader.exec_module(module)
    client = TestClient(module.app, raise_server_exceptions=False)
    big = b"x" * (1024 * 1024 + 1)
    headers = {"Content-Type": "application/json"}

    assert client.post("/intake", content=big, headers=headers).status_code == 401
    wrong = {**headers, "Authorization": "Bearer wrong"}
    assert client.post("/intake", content=big, headers=wrong).status_code == 401
    right = {**headers, "Authorization": f"Bearer {shared}"}
    assert client.post("/intake", content=big, headers=right).status_code == 413


def test_largest_chat_history_the_handler_uses_fits_under_the_limit(body_limit, api_main):
    import json

    chat = sys.modules["routers.chat"]
    history = {
        "messages": [
            {"role": "user", "content": "\u00e9" * chat.MAX_MESSAGE_CHARS}
            for _ in range(chat.MAX_MESSAGES)
        ]
    }
    assert len(json.dumps(history).encode("utf-8")) < body_limit.MAX_REQUEST_BODY_BYTES


# ── T-705: blocking handlers run in the threadpool ───────────────────────────


@pytest.mark.parametrize("name", ["test_access", "test_connection_aws", "start_discovery"])
def test_blocking_handlers_are_plain_functions(api_main, name):
    assert not inspect.iscoroutinefunction(getattr(api_main, name))


def _loop_running_here() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


def test_test_access_calls_the_sdk_off_the_event_loop(client, monkeypatch):
    seen: list[bool] = []

    class _Sub:
        subscription_id = "00000000-0000-0000-0000-000000000001"
        display_name = "hcw-sample-sub"

    class _FakeSubscriptionClient:
        def __init__(self, *_args, **_kwargs) -> None:
            seen.append(_loop_running_here())
            self.subscriptions = types.SimpleNamespace(list=lambda: [_Sub()])

    fake_azure = types.ModuleType("azure")
    fake_azure.__path__ = []  # type: ignore[attr-defined]
    fake_mgmt = types.ModuleType("azure.mgmt")
    fake_mgmt.__path__ = []  # type: ignore[attr-defined]
    fake_subscription = types.ModuleType("azure.mgmt.subscription")
    fake_subscription.SubscriptionClient = _FakeSubscriptionClient  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "azure", fake_azure)
    monkeypatch.setitem(sys.modules, "azure.mgmt", fake_mgmt)
    monkeypatch.setitem(sys.modules, "azure.mgmt.subscription", fake_subscription)
    import network_assessment.core.auth as core_auth

    monkeypatch.setattr(core_auth, "build_azure_credential", lambda: object())

    resp = client.post(
        "/discovery/test-access",
        json={"tenant_id": "t", "subscription_ids": ["00000000-0000-0000-0000-000000000001"]},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["ok"] is True
    assert seen == [False]


def test_start_discovery_writes_the_job_off_the_event_loop(client, api_main, monkeypatch):
    seen: list[bool] = []
    monkeypatch.setattr(
        api_main, "_update_job", lambda *_a, **_k: seen.append(_loop_running_here())
    )
    monkeypatch.setattr(api_main, "_run_azure_discovery", lambda _request: None)

    resp = client.post(
        "/discovery/start",
        json={"job_id": "job-1", "engagement_id": "eng-1", "tenant_id": "t"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"job_id": "job-1", "status": "RUNNING"}
    assert seen == [False]


@pytest.mark.skipif(importlib.util.find_spec("boto3") is None, reason="the [aws] extra is absent")
def test_test_connection_aws_calls_the_sdk_off_the_event_loop(client, monkeypatch):
    seen: list[bool] = []

    class _Sts:
        def get_caller_identity(self) -> dict:
            return {"Account": "000000000000"}

        def assume_role(self, **_kwargs) -> dict:
            return {"AssumedRoleUser": {"Arn": "arn:aws:sts::000000000000:assumed-role/x/y"}}

    class _Session:
        def __init__(self, *_args, **_kwargs) -> None:
            seen.append(_loop_running_here())

        def client(self, _name: str) -> _Sts:
            return _Sts()

    fake_boto3 = types.ModuleType("boto3")
    fake_boto3.Session = _Session  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "boto3", fake_boto3)

    resp = client.post(
        "/discovery/test-connection-aws",
        json={
            "role_arn": "arn:aws:iam::000000000000:role/x",
            "access_key_id": "AKIAEXAMPLE",
            "secret_access_key": "not-a-secret",
        },
    )
    assert resp.status_code == 200, resp.text
    assert seen == [False]


def test_web_tier_trims_chat_history_to_what_the_api_reads(api_main):
    """The web tier forwards only the last MAX_MESSAGES of MAX_MESSAGE_CHARS (T-717).

    Without that, a long conversation's whole history would pass 1 MiB and get a 413;
    the two pairs of numbers must stay the same.
    """
    import re
    from pathlib import Path

    chat = sys.modules["routers.chat"]
    ts = (
        Path(__file__).resolve().parents[2]
        / "apps"
        / "network-assessment-web"
        / "lib"
        / "chat-history.ts"
    ).read_text(encoding="utf-8")
    assert re.search(rf"CHAT_MAX_MESSAGES = {chat.MAX_MESSAGES};", ts)
    assert re.search(rf"CHAT_MAX_MESSAGE_CHARS = {chat.MAX_MESSAGE_CHARS};", ts)


def test_real_app_answers_413_for_a_body_sent_without_a_length(client, body_limit):
    """Chunked: FastAPI re-raises the 413 from its own body parsing (an HTTPException)."""

    def pieces():
        for _ in range(17):
            yield b"x" * 65536

    resp = client.post(
        "/chat/eng-1", content=pieces(), headers={"Content-Type": "application/json"}
    )
    assert resp.status_code == 413
    assert resp.json() == {"detail": body_limit.too_large_detail(body_limit.MAX_REQUEST_BODY_BYTES)}
