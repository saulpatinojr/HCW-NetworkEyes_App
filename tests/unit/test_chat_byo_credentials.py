"""The chat router's handling of the bring-your-own AI keys (security review 2026-12-18).

Covers ``_load_byo_credentials`` in ``apps/network-assessment-api/routers/chat.py``,
which had no test (finding M3):

* a ``saas`` deployment decrypts nothing, even when a key is still stored;
* in ``byo-api`` mode only the provider that will answer is decrypted (finding L4);
* a key that no longer decrypts fails closed;
* a failed provider call logs the error's class and HTTP status only (finding L10).

No database, no provider and no real key: the settings are a plain dict, the
keys are obvious fakes, and the encryption key is a fixed fixture.
"""

from __future__ import annotations

import importlib.util
import logging
import sys
import types
from pathlib import Path

import pytest

from network_assessment.core.credential_crypto import KEY_ENV, CredentialCryptoError, encrypt

_REPO_ROOT = Path(__file__).resolve().parents[2]
_API_MAIN = _REPO_ROOT / "apps" / "network-assessment-api" / "main.py"

# 32 bytes of 0x0b and of 0x0c — test fixtures, not credentials.
FIXTURE_KEY_B64 = "CwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCws="  # pragma: allowlist secret
OTHER_KEY_B64 = "DAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAw="  # pragma: allowlist secret
FAKE_ANTHROPIC = "sk-ant-test-not-a-real-key"  # pragma: allowlist secret
FAKE_OPENAI = "sk-test-not-a-real-key"  # pragma: allowlist secret

ANTHROPIC_KEY_ROW = "ai.byo.anthropic.apiKey"
OPENAI_KEY_ROW = "ai.byo.openai.apiKey"


def _skip_reason() -> str | None:
    for dep in ("fastapi", "httpx", "starlette", "pydantic", "psycopg2"):
        if importlib.util.find_spec(dep) is None:
            return f"{dep} not installed in this environment"
    return None


_SKIP_REASON = _skip_reason()
pytestmark = pytest.mark.skipif(
    _SKIP_REASON is not None,
    reason=f"the chat router needs the API dependencies: {_SKIP_REASON}",
)


@pytest.fixture(scope="module")
def chat() -> types.ModuleType:
    """``routers/chat.py``, loaded the way the API loads it (through ``main.py``;
    the same loader as tests/unit/test_network_assessment_api_error_paths.py)."""
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))
    module_name = "network_assessment_api_main_under_test"
    if module_name not in sys.modules:
        spec = importlib.util.spec_from_file_location(module_name, _API_MAIN)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
    return sys.modules["routers.chat"]


@pytest.fixture
def byo_env(monkeypatch):
    monkeypatch.setenv("NETWORK_ASSESSMENT_AI_MODE", "byo-api")
    monkeypatch.setenv(KEY_ENV, FIXTURE_KEY_B64)
    monkeypatch.delenv("NETWORK_ASSESSMENT_AI_ENGINE_DEFAULT", raising=False)


@pytest.fixture
def decrypted(chat, monkeypatch) -> list[str]:
    """Every value the router decrypts, in order."""
    seen: list[str] = []
    real = chat.decrypt

    def spy(blob: str) -> str:
        plaintext = real(blob)
        seen.append(plaintext)
        return plaintext

    monkeypatch.setattr(chat, "decrypt", spy)
    return seen


def _both_keys() -> dict[str, str]:
    return {ANTHROPIC_KEY_ROW: encrypt(FAKE_ANTHROPIC), OPENAI_KEY_ROW: encrypt(FAKE_OPENAI)}


@pytest.mark.parametrize("mode", ["saas", "", "byo", "BYO-API"])
def test_nothing_is_decrypted_unless_the_mode_is_byo_api(
    chat, byo_env, decrypted, monkeypatch, mode
):
    """A key left over from an earlier byo-api deployment is never read in saas
    mode, and an unset or unknown mode means saas."""
    settings = _both_keys()
    monkeypatch.setenv("NETWORK_ASSESSMENT_AI_MODE", mode)

    assert chat._load_byo_credentials(settings) == ({}, {})
    assert decrypted == []


def test_saas_mode_needs_no_encryption_key(chat, byo_env, monkeypatch):
    settings = _both_keys()
    monkeypatch.setenv("NETWORK_ASSESSMENT_AI_MODE", "saas")
    monkeypatch.delenv(KEY_ENV)

    assert chat._load_byo_credentials(settings) == ({}, {})


def test_no_stored_key_decrypts_nothing(chat, byo_env, decrypted):
    keys, models = chat._load_byo_credentials({"ai.byo.openai.model": "gpt-test"})

    assert keys == {}
    assert models == {"anthropic": None, "openai": "gpt-test"}
    assert decrypted == []


@pytest.mark.parametrize(
    ("row", "provider", "plaintext"),
    [(ANTHROPIC_KEY_ROW, "anthropic", FAKE_ANTHROPIC), (OPENAI_KEY_ROW, "openai", FAKE_OPENAI)],
)
def test_a_single_stored_key_is_the_one_decrypted(
    chat, byo_env, decrypted, row, provider, plaintext
):
    # A stored engine switch that points at the other provider does not matter.
    settings = {row: encrypt(plaintext), "ai.activeEngine": "azure-openai"}

    keys, _ = chat._load_byo_credentials(settings)

    assert keys == {provider: plaintext}
    assert decrypted == [plaintext]


@pytest.mark.parametrize(
    ("stored_engine", "env_default", "provider", "plaintext"),
    [
        ("openai", None, "openai", FAKE_OPENAI),  # the admin's toggle wins
        ("anthropic", "openai", "anthropic", FAKE_ANTHROPIC),
        (None, "openai", "openai", FAKE_OPENAI),  # then the env default
        ("bedrock", None, "anthropic", FAKE_ANTHROPIC),  # another mode's value is skipped
        (None, None, "anthropic", FAKE_ANTHROPIC),  # then the first of BYO_ENGINES
    ],
)
def test_with_two_stored_keys_only_the_active_provider_is_decrypted(  # noqa: PLR0913
    chat, byo_env, decrypted, monkeypatch, stored_engine, env_default, provider, plaintext
):
    settings = _both_keys()
    if stored_engine:
        settings["ai.activeEngine"] = stored_engine
    if env_default:
        monkeypatch.setenv("NETWORK_ASSESSMENT_AI_ENGINE_DEFAULT", env_default)

    keys, _ = chat._load_byo_credentials(settings)

    assert keys == {provider: plaintext}
    assert decrypted == [plaintext]  # the other provider's key was never decrypted


def test_the_agent_uses_the_provider_whose_key_was_decrypted(chat, byo_env):
    """The router and the agent pick the same provider: the agent is handed one
    key and resolves to it."""
    from network_assessment.ai_engine.chat_agent import GroundedChatAgent

    settings = {**_both_keys(), "ai.activeEngine": "openai"}
    keys, models = chat._load_byo_credentials(settings)

    agent = GroundedChatAgent(engine=settings["ai.activeEngine"], byo_keys=keys, byo_models=models)
    assert agent.engine == "openai"


def test_a_key_that_no_longer_decrypts_fails_closed(chat, byo_env, monkeypatch):
    """CREDENTIAL_ENCRYPTION_KEY changed after the key was saved: an error, never
    a silent fall back to the other provider or to no key. The error carries the
    plain sentence (independent review 2026-12-18, M-b)."""
    settings = {**_both_keys(), "ai.activeEngine": "openai"}
    monkeypatch.setenv(KEY_ENV, OTHER_KEY_B64)

    with pytest.raises(CredentialCryptoError) as caught:
        chat._load_byo_credentials(settings)

    assert isinstance(caught.value, chat.ByoKeyUndecryptableError)
    assert str(caught.value) == chat.BYO_KEY_UNDECRYPTABLE_DETAIL
    assert caught.value.__cause__ is None  # nothing from the cipher is carried along
    assert FAKE_OPENAI not in str(caught.value)
    assert FIXTURE_KEY_B64 not in str(caught.value)
    assert OTHER_KEY_B64 not in str(caught.value)


def test_the_router_reads_only_the_key_and_model_rows(chat):
    """The web tier also keeps an acknowledgement and a history row per provider;
    the API tier has no use for them and does not select them."""
    assert set(chat.AI_SETTING_KEYS) == {
        "ai.activeEngine",
        "ai.byo.anthropic.apiKey",
        "ai.byo.openai.apiKey",
        "ai.byo.anthropic.model",
        "ai.byo.openai.model",
    }


def test_a_failed_provider_call_logs_class_and_status_only(chat, byo_env, monkeypatch, caplog):
    """Finding L10: the provider's error text (which can repeat the prompt or name
    the key) reaches neither the log nor the caller."""
    from fastapi import HTTPException

    provider_text = f"invalid x-api-key {FAKE_ANTHROPIC} for prompt about vnet-hub 10.0.0.0/16"

    class _ProviderError(Exception):
        status_code = 401

    class _FailingAgent:
        def __init__(self, **_kwargs):
            pass

        def answer(self, *_args):
            raise _ProviderError(provider_text)

    monkeypatch.setattr(chat, "DATABASE_URL", "postgresql://unused.invalid/db")
    monkeypatch.setattr(chat, "_load_findings", lambda _id: [])
    monkeypatch.setattr(chat, "_load_stat_summary", lambda _id: {})
    monkeypatch.setattr(chat, "_load_topology_classification", lambda _id: (None, None))
    monkeypatch.setattr(
        chat, "_load_ai_settings", lambda: {ANTHROPIC_KEY_ROW: encrypt(FAKE_ANTHROPIC)}
    )
    monkeypatch.setattr(chat, "GroundedChatAgent", _FailingAgent)

    request = chat.ChatRequest(messages=[chat.ChatMessage(role="user", content="What is risky?")])
    with caplog.at_level(logging.DEBUG), pytest.raises(HTTPException) as caught:
        chat.chat("eng-1", request)

    assert caught.value.status_code == 502
    assert provider_text not in str(caught.value.detail)
    assert FAKE_ANTHROPIC not in caplog.text
    assert "vnet-hub" not in caplog.text
    assert "_ProviderError (HTTP 401)" in caplog.text
    assert all(record.exc_info is None for record in caplog.records)


# ── The plain sentence reaches the caller (independent review 2026-12-18, M-b) ──

# The same text is pinned in the web tier's chat route test, which checks that the
# route passes it on whole.
_EXPECTED_SENTENCE = (
    "The stored AI API key can no longer be decrypted because the appliance's encryption key "
    "(CREDENTIAL_ENCRYPTION_KEY) was changed. An administrator must paste the API key again "
    "on the AI Engine page."
)


def _quiet_chat(chat, monkeypatch, settings):
    monkeypatch.setattr(chat, "DATABASE_URL", "postgresql://unused.invalid/db")
    monkeypatch.setattr(chat, "_load_findings", lambda _id: [])
    monkeypatch.setattr(chat, "_load_stat_summary", lambda _id: {})
    monkeypatch.setattr(chat, "_load_topology_classification", lambda _id: (None, None))
    monkeypatch.setattr(chat, "_load_ai_settings", lambda: settings)
    return chat.ChatRequest(messages=[chat.ChatMessage(role="user", content="What is risky?")])


def test_chat_answers_503_with_the_plain_sentence_when_the_key_no_longer_decrypts(
    chat, byo_env, monkeypatch
):
    from fastapi import HTTPException

    settings = {ANTHROPIC_KEY_ROW: encrypt(FAKE_ANTHROPIC)}
    request = _quiet_chat(chat, monkeypatch, settings)
    monkeypatch.setenv(KEY_ENV, OTHER_KEY_B64)

    with pytest.raises(HTTPException) as caught:
        chat.chat("eng-1", request)

    assert caught.value.status_code == 503
    assert caught.value.detail == _EXPECTED_SENTENCE
    assert chat.BYO_KEY_UNDECRYPTABLE_DETAIL == _EXPECTED_SENTENCE
    # The web tier's chat route shortens a longer backend message.
    assert len(_EXPECTED_SENTENCE) <= 220
    assert "\n" not in _EXPECTED_SENTENCE
    assert FAKE_ANTHROPIC not in caught.value.detail


@pytest.mark.parametrize(
    ("key_value", "expected"),
    [
        (None, "CREDENTIAL_ENCRYPTION_KEY is not set"),
        ("not base64!", "CREDENTIAL_ENCRYPTION_KEY is not valid base64"),
    ],
)
def test_a_missing_or_malformed_encryption_key_keeps_its_own_message(
    chat, byo_env, monkeypatch, key_value, expected
):
    """Those messages already say what to fix, and name the setting, never its value."""
    from fastapi import HTTPException

    settings = {ANTHROPIC_KEY_ROW: encrypt(FAKE_ANTHROPIC)}
    request = _quiet_chat(chat, monkeypatch, settings)
    if key_value is None:
        monkeypatch.delenv(KEY_ENV)
    else:
        monkeypatch.setenv(KEY_ENV, key_value)

    with pytest.raises(HTTPException) as caught:
        chat.chat("eng-1", request)

    assert caught.value.status_code == 503
    assert caught.value.detail == expected


def test_a_stored_value_of_the_wrong_shape_keeps_the_helper_message(chat, byo_env):
    with pytest.raises(CredentialCryptoError, match="Invalid ciphertext format") as caught:
        chat._load_byo_credentials({ANTHROPIC_KEY_ROW: "not-a-stored-value"})
    assert not isinstance(caught.value, chat.ByoKeyUndecryptableError)


# ── Log lines on the chat path hold no provider or network text (M-c) ────────


def test_a_failed_topology_classification_logs_the_error_class_only(chat, monkeypatch, caplog):
    class _Cursor:
        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def execute(self, *_args):
            pass

        def fetchone(self):
            # Not a valid topology: the model's validation error would quote this text.
            return {"topologyJson": '{"subscriptions": "vnet-hub 10.0.0.0/16"}'}

    class _Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def cursor(self):
            return _Cursor()

    monkeypatch.setattr(chat, "_get_db", lambda: _Connection())

    with caplog.at_level(logging.DEBUG):
        assert chat._load_topology_classification("eng-secret-id") == (None, None)

    assert "topology classify failed: ValidationError" in caplog.text
    assert "vnet-hub" not in caplog.text
    assert "eng-secret-id" not in caplog.text
