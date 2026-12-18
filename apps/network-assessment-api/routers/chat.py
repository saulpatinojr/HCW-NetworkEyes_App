"""Chat router — grounded copilot Q&A per engagement (Phase G).

Stateless: each POST loads the engagement's persisted Finding rows,
MetricRecord summary and latest discovery topology from Postgres, builds a
GroundingContext, and asks network_assessment.ai_engine.chat_agent.GroundedChatAgent for an
answer over that context only. No conversation state is stored server-side —
the client resends the full message list each turn.

The active AI engine follows the same AppSetting 'ai.activeEngine' switch
the web tier uses (apps/network-assessment-web/lib/ai-engine.ts). In bring-your-own mode
(NETWORK_ASSESSMENT_AI_MODE=byo-api) the admin-entered Anthropic/OpenAI keys are read from
the same table (ai.byo.<provider>.apiKey, AES-256-GCM blobs written by
lib/crypto.ts) and decrypted here with network_assessment.core.credential_crypto. Keys never
leave this process and are never logged.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from cryptography.exceptions import InvalidTag
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

# Ensure the repo root is on the path so `network_assessment` package is importable.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from network_assessment.ai_engine.chat_agent import (
    BYO_ENGINES,
    MODE_BYO_API,
    ChatConfigError,
    GroundedChatAgent,
    build_grounding_context,
    resolve_ai_mode,
    resolve_engine,
)
from network_assessment.api_errors import redact_exception, sanitize_downstream_error
from network_assessment.api_status import Outcome, status_for
from network_assessment.core.credential_crypto import CredentialCryptoError, decrypt

logger = logging.getLogger("network-assessment-api.chat")

import db  # noqa: E402, I001 — apps/network-assessment-api is on sys.path (see main.py)

DATABASE_URL = os.environ.get("DATABASE_URL", "")

# Keep in sync with apps/network-assessment-web/lib/ai-engine.ts AI_ENGINE_SETTING_KEY and
# lib/ai-byo-credentials.ts byoSettingKey()
AI_ENGINE_SETTING_KEY = "ai.activeEngine"


def _byo_setting_key(provider: str, field: str) -> str:
    return f"ai.byo.{provider}.{field}"


AI_SETTING_KEYS = (
    AI_ENGINE_SETTING_KEY,
    *(_byo_setting_key(p, "apiKey") for p in BYO_ENGINES),
    *(_byo_setting_key(p, "model") for p in BYO_ENGINES),
)

# What the caller is told when the stored bring-your-own key no longer decrypts. That happens when
# CREDENTIAL_ENCRYPTION_KEY was changed after the key was saved (there is no re-encryption), or the
# stored value was altered. The low-level helper says "Ciphertext is tampered or the key is wrong",
# which tells an administrator nothing they can act on; this is the plain sentence, used at the chat
# boundary only. It is kept under 220 characters because the web tier's chat route shortens a longer
# backend message (lib/summarize-error.ts), and it names no provider and holds no key material.
# The web tier's own AI calls have a longer sentence of their own (undecryptableKeyMessage in
# apps/network-assessment-web/lib/ai-byo-credentials.ts).
BYO_KEY_UNDECRYPTABLE_DETAIL = (
    "The stored AI API key can no longer be decrypted because the appliance's encryption key "
    "(CREDENTIAL_ENCRYPTION_KEY) was changed. An administrator must paste the API key again "
    "on the AI Engine page."
)


class ByoKeyUndecryptableError(CredentialCryptoError):
    """The stored key did not decrypt under the current encryption key. Its text is the
    fixed sentence above, so the router can return it to the caller as it is."""


MAX_MESSAGES = 30
MAX_MESSAGE_CHARS = 4000

router = APIRouter(prefix="/chat", tags=["chat"])


def _get_db():
    # Pooled connection with ``with conn:`` transaction semantics (T-704).
    return db.connection(DATABASE_URL)


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant" | "system" (system turns are ignored)
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(default_factory=list)


def _load_findings(engagement_id: str) -> list[dict]:
    with _get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT id, title, severity, category, description,
                          "trafficDirection", region, "resourceType",
                          "estCostImpact", "credentialId"
                   FROM "Finding" WHERE "engagementId" = %s""",
                (engagement_id,),
            )
            rows = cur.fetchall()
    return [dict(row) for row in rows]


def _load_stat_summary(engagement_id: str) -> dict:
    """Compact rollups from MetricRecord rows (Phase C) for the prompt."""
    with _get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT "trafficDirection", severity,
                          SUM("findingCount") AS findings,
                          SUM("estMonthlyCostImpact") AS cost
                   FROM "MetricRecord" WHERE "engagementId" = %s
                   GROUP BY "trafficDirection", severity""",
                (engagement_id,),
            )
            rows = cur.fetchall()

    by_direction: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    total_cost = 0.0
    for row in rows:
        direction = row["trafficDirection"] or "unclassified"
        severity = row["severity"] or "UNKNOWN"
        count = int(row["findings"] or 0)
        by_direction[direction] = by_direction.get(direction, 0) + count
        by_severity[severity] = by_severity.get(severity, 0) + count
        total_cost += float(row["cost"] or 0.0)

    if not rows:
        return {}
    return {
        "findings_by_traffic_direction": by_direction,
        "findings_by_severity": by_severity,
        "total_est_monthly_cost_impact_usd [VERIFY]": round(total_cost, 2),
    }


def _load_topology_classification(engagement_id: str) -> tuple[str | None, str | None]:
    """Classify the latest discovery topology. Best effort — (None, None)
    when no checkpoint exists or parsing fails."""
    with _get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT "topologyJson" FROM "DiscoveryJob"
                   WHERE "engagementId" = %s AND "topologyJson" IS NOT NULL
                   ORDER BY "updatedAt" DESC LIMIT 1""",
                (engagement_id,),
            )
            row = cur.fetchone()
    if not row or not row["topologyJson"]:
        return None, None
    try:
        from network_assessment.core.topology.azure import AzureTopology
        from network_assessment.modules.network.analysis.topology_classifier import (
            classify_topology,
        )

        classification = classify_topology(AzureTopology.model_validate_json(row["topologyJson"]))
        return classification.pattern, classification.rationale
    except Exception as exc:  # noqa: BLE001 — grounding metadata only, never fatal
        # The error's class only: its text can quote the stored topology (resource names,
        # address ranges), and the engagement id is not needed to act on this line.
        logger.warning("topology classify failed: %s", redact_exception(exc))
        return None, None


def _load_ai_settings() -> dict[str, str]:
    """Read the engine switch and BYO provider settings in one round trip.

    Empty on any failure — a settings read must never block chat; the agent
    then resolves from env alone (saas) or reports the missing key (byo-api).
    """
    try:
        with _get_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT key, value FROM "AppSetting" WHERE key = ANY(%s)',
                    (list(AI_SETTING_KEYS),),
                )
                rows = cur.fetchall()
        return {row["key"]: row["value"] for row in rows if row.get("value")}
    except Exception:  # noqa: BLE001 — setting read must never block chat
        logger.warning("AppSetting read failed; resolving AI engine from env only")
        return {}


def _load_byo_credentials(
    settings: dict[str, str],
) -> tuple[dict[str, str | None], dict[str, str | None]]:
    """Decrypt the admin-entered BYO key that this request will use, and no other.

    Only in byo-api mode, so a saas appliance never needs CREDENTIAL_ENCRYPTION_KEY
    in the API container and never reads a key left over from an earlier deployment.

    Which provider answers is decided first, from which keys are *stored* (no
    decryption), by the same ``resolve_engine`` rules the agent applies: one stored
    key wins outright; with two, the ``ai.activeEngine`` setting, then the env
    default, then the first of ``BYO_ENGINES``. Only that provider's key is then
    decrypted, so the other key is never held in memory for a request that does not
    use it. With no key stored nothing is decrypted and the agent reports it.
    """
    if resolve_ai_mode() != MODE_BYO_API:
        return {}, {}
    stored = {p for p in BYO_ENGINES if settings.get(_byo_setting_key(p, "apiKey"))}
    models = {
        provider: settings.get(_byo_setting_key(provider, "model")) for provider in BYO_ENGINES
    }
    if not stored:
        return {}, models
    active = resolve_engine(
        settings.get(AI_ENGINE_SETTING_KEY), mode=MODE_BYO_API, configured=stored
    )
    try:
        key = decrypt(settings[_byo_setting_key(active, "apiKey")])
    except CredentialCryptoError as exc:
        # Only the "did not decrypt" case gets the plain sentence. A missing or malformed
        # encryption key, or a stored value of the wrong shape, keeps the helper's own
        # message, which already names what to fix.
        if isinstance(exc.__cause__, InvalidTag):
            raise ByoKeyUndecryptableError(BYO_KEY_UNDECRYPTABLE_DETAIL) from None
        raise
    return {active: key}, models


@router.post("/{engagement_id}")
def chat(engagement_id: str, request: ChatRequest) -> dict:
    """Grounded Q&A over the engagement's findings + metrics + topology."""
    if not DATABASE_URL:
        raise HTTPException(
            status_code=status_for(Outcome.NOT_CONFIGURED),
            detail="DATABASE_URL not configured",
        )
    if not request.messages:
        raise HTTPException(
            status_code=status_for(Outcome.INVALID_REQUEST),
            detail="messages must not be empty",
        )

    messages = [
        {"role": m.role, "content": m.content[:MAX_MESSAGE_CHARS]}
        for m in request.messages[-MAX_MESSAGES:]
    ]

    findings = _load_findings(engagement_id)
    stat_summary = _load_stat_summary(engagement_id)
    pattern, rationale = _load_topology_classification(engagement_id)

    context = build_grounding_context(
        engagement_id=engagement_id,
        findings=findings,
        stat_summary=stat_summary,
        topology_pattern=pattern,
        topology_rationale=rationale,
    )

    try:
        settings = _load_ai_settings()
        byo_keys, byo_models = _load_byo_credentials(settings)
        agent = GroundedChatAgent(
            engine=settings.get(AI_ENGINE_SETTING_KEY),
            byo_keys=byo_keys,
            byo_models=byo_models,
        )
        result = agent.answer(messages, context)
    except (ChatConfigError, CredentialCryptoError) as exc:
        # Both are operator configuration problems (no engine / no key / bad
        # encryption key), not caller errors and not upstream failures.
        raise HTTPException(
            status_code=status_for(Outcome.NOT_CONFIGURED), detail=str(exc)
        ) from exc
    except Exception as exc:  # noqa: BLE001 — surface upstream failures as 502
        # The caller gets a sanitized, category-level message with no raw text
        # (Requirement 2.3). The log gets the error's class and HTTP status only:
        # an AI provider's error text can repeat parts of the prompt (network
        # details, a user's question) or name the key, so it is not logged here.
        sanitized = sanitize_downstream_error(
            exc,
            logger=logger,
            context=f"chat completion for {engagement_id}",
            log_raw_detail=False,
        )
        raise HTTPException(
            status_code=status_for(sanitized.outcome),
            detail=sanitized.client_message,
        ) from exc

    return {
        "answer": result.text,
        "citations": [c.model_dump() for c in result.citations],
        "engine": result.engine,
        "grounding": {
            "findings_in_context": len(context.findings),
            "total_findings": context.total_finding_count,
            "truncated": context.truncated,
            "topology_pattern": context.topology_pattern,
        },
    }


__all__ = ["router"]
