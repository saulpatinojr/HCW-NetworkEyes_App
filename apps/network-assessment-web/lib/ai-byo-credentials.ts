import Anthropic from "@anthropic-ai/sdk";
import OpenAI from "openai";

import {
  assertEncryptionKeyUsable,
  CredentialCryptoError,
  DECRYPT_FAILED_MESSAGE,
  decrypt,
  encrypt,
} from "@/lib/crypto";
import { prisma } from "@/lib/prisma";

import { BYO_DISCLOSURE_REQUIRED_MESSAGE, BYO_DISCLOSURE_VERSION } from "./ai-byo-disclosure";
import { AiEngineUnavailableError, BYO_ENGINES, clean, type ByoProvider } from "./ai-engine-rules";
import { getAiMode } from "./ai-mode";

/**
 * Bring-your-own AI provider keys — the only secrets an admin enters in the
 * app UI. Stored as AppSetting rows (global singletons, like ai.activeEngine),
 * AES-256-GCM encrypted with the same lib/crypto.ts helper the cloud
 * credentials use. network-assessment-api reads the same rows and decrypts them with
 * network_assessment/core/credential_crypto.py — keep the key names in sync with
 * apps/network-assessment-api/routers/chat.py.
 *
 *   ai.byo.<provider>.apiKey           encrypted blob
 *   ai.byo.<provider>.keyHint          last four characters, for the admin page
 *   ai.byo.<provider>.model            optional model override
 *   ai.byo.<provider>.acknowledgement  who ticked "I understand what is sent", when, and which wording (JSON)
 *   ai.byo.<provider>.history          every save and removal of the key: what, who, when (JSON list, newest last)
 *
 * The API tier reads only apiKey and model. Decrypted keys never leave the server and are never
 * returned to the client; the acknowledgement and history rows hold user ids and times, never a key.
 */

type ByoField = "apiKey" | "keyHint" | "model" | "acknowledgement" | "history";

export function byoSettingKey(provider: ByoProvider, field: ByoField): string {
  return `ai.byo.${provider}.${field}`;
}

/**
 * The providers' own addresses, written here once so a client is never built from the
 * ANTHROPIC_BASE_URL or OPENAI_BASE_URL environment variables (the vendor libraries read those
 * when no address is given, which would let a changed environment send the key somewhere else).
 * Read from the installed libraries: @anthropic-ai/sdk client.js (`baseURL || "https://api.anthropic.com"`)
 * and openai client.js (`"https://api.openai.com/v1"`). The Python side has the same pair in
 * network_assessment/ai_engine/chat_agent.py.
 */
export const BYO_PROVIDER_BASE_URLS: Readonly<Record<ByoProvider, string>> = {
  anthropic: "https://api.anthropic.com",
  openai: "https://api.openai.com/v1",
};

/** How long the check of a pasted key against the provider may take before it gives up. */
export const BYO_KEY_PROBE_TIMEOUT_MS = 10_000;

/** How many save and removal records are kept per provider; the oldest drop off first. */
export const BYO_HISTORY_LIMIT = 50;

export type ByoCredentialStatus = {
  configured: boolean;
  hint: string | null;
  model: string | null;
};

export type ByoCredentialPresence = Record<ByoProvider, ByoCredentialStatus>;

export type ByoKeyEventAction = "saved" | "replaced" | "removed";

/** One line of the record: what happened to a provider's key, who did it (user id) and when (ISO time). */
export type ByoKeyEvent = {
  action: ByoKeyEventAction;
  by: string;
  at: string;
  /** On a save: the version of the disclosure wording the administrator ticked. */
  disclosureVersion?: string;
};

export type ByoKeyHistory = Record<ByoProvider, ByoKeyEvent[]>;

export const PROVIDER_LABELS: Readonly<Record<ByoProvider, string>> = {
  anthropic: "Anthropic Claude",
  openai: "OpenAI",
};

const PRESENCE_KEYS = BYO_ENGINES.flatMap((provider) =>
  (["apiKey", "keyHint", "model"] as const).map((field) => byoSettingKey(provider, field)),
);

export function emptyByoPresence(): ByoCredentialPresence {
  return {
    anthropic: { configured: false, hint: null, model: null },
    openai: { configured: false, hint: null, model: null },
  };
}

/** Presence + hint only — never decrypts. Admin page only: the hint is the key's last four characters. */
export async function getByoCredentialPresence(): Promise<ByoCredentialPresence> {
  const rows = await prisma.appSetting.findMany({
    where: { key: { in: PRESENCE_KEYS } },
    select: { key: true, value: true },
  });
  const byKey = new Map(rows.map((row) => [row.key, row.value]));

  const presence = emptyByoPresence();
  for (const provider of BYO_ENGINES) {
    presence[provider] = {
      configured: Boolean(clean(byKey.get(byoSettingKey(provider, "apiKey")))),
      hint: clean(byKey.get(byoSettingKey(provider, "keyHint"))) || null,
      model: clean(byKey.get(byoSettingKey(provider, "model"))) || null,
    };
  }
  return presence;
}

const EVENT_ACTIONS: readonly string[] = ["saved", "replaced", "removed"];

/**
 * Read a stored history value. Anything that is not a list of well-formed records is dropped,
 * never thrown on. That has one consequence to know: a value that is not readable JSON is read as
 * an empty list, so the next save or removal writes a new list in its place and the unreadable
 * value is gone. (Only someone writing to the database by hand can produce such a value.)
 */
export function parseByoKeyHistory(value: string | null | undefined): ByoKeyEvent[] {
  if (!value) return [];
  let parsed: unknown;
  try {
    parsed = JSON.parse(value);
  } catch {
    return [];
  }
  if (!Array.isArray(parsed)) return [];
  const events: ByoKeyEvent[] = [];
  for (const item of parsed) {
    if (!item || typeof item !== "object") continue;
    const { action, by, at, disclosureVersion } = item as Record<string, unknown>;
    if (typeof action !== "string" || !EVENT_ACTIONS.includes(action)) continue;
    if (typeof by !== "string" || typeof at !== "string") continue;
    events.push({
      action: action as ByoKeyEventAction,
      by,
      at,
      ...(typeof disclosureVersion === "string" ? { disclosureVersion } : {}),
    });
  }
  return events;
}

/** The record of saves and removals for each provider, oldest first. Holds user ids and times, never a key. */
export async function getByoKeyHistory(): Promise<ByoKeyHistory> {
  const rows = await prisma.appSetting.findMany({
    where: { key: { in: BYO_ENGINES.map((provider) => byoSettingKey(provider, "history")) } },
    select: { key: true, value: true },
  });
  const byKey = new Map(rows.map((row) => [row.key, row.value]));
  return {
    anthropic: parseByoKeyHistory(byKey.get(byoSettingKey("anthropic", "history"))),
    openai: parseByoKeyHistory(byKey.get(byoSettingKey("openai", "history"))),
  };
}

/**
 * The sentence for a stored key that no longer decrypts. The web tier's own AI calls (analysis,
 * compliance check, reports) show it to the user through byoKeyProblemMessage() below. Chat does
 * not come through here: it runs in the API tier, which has its own, shorter sentence for the same
 * case (BYO_KEY_UNDECRYPTABLE_DETAIL in apps/network-assessment-api/routers/chat.py).
 */
export function undecryptableKeyMessage(provider: ByoProvider): string {
  return (
    `The stored ${PROVIDER_LABELS[provider]} API key can no longer be decrypted. This happens when the ` +
    "appliance's encryption key (CREDENTIAL_ENCRYPTION_KEY) was changed after the API key was saved. " +
    "An administrator must paste the API key again on the AI Engine page."
  );
}

/** A stored key that cannot be read back. The engine is unavailable until the key is pasted again. */
export class ByoKeyUndecryptableError extends AiEngineUnavailableError {}

/**
 * The sentence to show a user when an AI call failed because the stored key cannot be read, or
 * null for every other error. A catch block uses this, and only this, to decide that an error's
 * text may be shown: a ByoKeyUndecryptableError is built here from fixed sentences (a provider
 * name and a setting name, never key material and never a provider's text), so its message is
 * safe to show. No other error's message is passed on.
 */
export function byoKeyProblemMessage(error: unknown): string | null {
  return error instanceof ByoKeyUndecryptableError ? error.message : null;
}

/** Server-only: the plaintext key for a transport call. */
export async function getDecryptedByoApiKey(provider: ByoProvider): Promise<string | null> {
  const row = await prisma.appSetting.findUnique({
    where: { key: byoSettingKey(provider, "apiKey") },
    select: { value: true },
  });
  const blob = clean(row?.value);
  if (!blob) return null;
  try {
    return decrypt(blob);
  } catch (error) {
    // Fail closed with a sentence an administrator can act on. A missing or malformed
    // encryption key keeps its own message (it names the setting, never its value).
    if (error instanceof CredentialCryptoError && error.message !== DECRYPT_FAILED_MESSAGE) {
      throw new ByoKeyUndecryptableError(
        `The stored ${PROVIDER_LABELS[provider]} API key cannot be read: ${error.message}.`,
      );
    }
    throw new ByoKeyUndecryptableError(undecryptableKeyMessage(provider));
  }
}

/** A save that was refused for a reason the administrator can fix; the message is shown on the page. */
export class ByoKeyRejectedError extends Error {}

/** Shown when a key is sent to a deployment that is not in bring-your-own mode. */
export const BYO_MODE_OFF_MESSAGE =
  "Bring-your-own keys are switched off on this deployment: its AI mode (NETWORK_ASSESSMENT_AI_MODE) is not byo-api. No key was saved.";

/**
 * Light-probe the key against the provider's models endpoint so a typo or a
 * revoked key surfaces at save time instead of on the first analysis run.
 * Only the HTTP status is reported back — never the key, never the provider's error text.
 */
export async function probeByoApiKey(provider: ByoProvider, apiKey: string): Promise<void> {
  const clientOptions = {
    apiKey,
    baseURL: BYO_PROVIDER_BASE_URLS[provider],
    maxRetries: 0,
    timeout: BYO_KEY_PROBE_TIMEOUT_MS,
  };
  try {
    if (provider === "anthropic") {
      await new Anthropic(clientOptions).models.list({ limit: 1 });
    } else {
      await new OpenAI(clientOptions).models.list();
    }
  } catch (error) {
    const status = (error as { status?: unknown }).status;
    if (status === 401 || status === 403) {
      throw new ByoKeyRejectedError(`${PROVIDER_LABELS[provider]} rejected this API key (HTTP ${status}).`);
    }
    throw new ByoKeyRejectedError(
      `Could not verify the ${PROVIDER_LABELS[provider]} key${typeof status === "number" ? ` (HTTP ${status})` : ""}. Check egress to the provider and try again.`,
    );
  }
}

export type SetByoApiKeyOptions = {
  /** True only when the administrator ticked the "I understand what is sent" box. Required. */
  disclosureAcknowledged: boolean;
  /** Tests switch the provider check off; nothing else should. */
  probe?: boolean;
};

/**
 * Check, encrypt and store a provider key, with the record of who saved it and that they
 * acknowledged what is sent to the provider. `actor` is the signed-in administrator's user id.
 *
 * Order matters: nothing is sent to the provider until the acknowledgement is present and the
 * encryption key is known to be usable, so a key is never checked and then lost.
 */
export async function setByoApiKey(
  provider: ByoProvider,
  apiKey: string,
  actor: string,
  options: SetByoApiKeyOptions,
): Promise<void> {
  // Checked here as well as in the server action, so any future caller is held to it too.
  if (getAiMode() !== "byo-api") throw new ByoKeyRejectedError(BYO_MODE_OFF_MESSAGE);
  const key = apiKey.trim();
  if (!key) throw new ByoKeyRejectedError("API key must not be empty.");
  if (!actor) throw new Error("A key can only be saved by a signed-in administrator.");
  if (options.disclosureAcknowledged !== true) {
    throw new ByoKeyRejectedError(BYO_DISCLOSURE_REQUIRED_MESSAGE);
  }
  try {
    assertEncryptionKeyUsable();
  } catch (error) {
    if (!(error instanceof CredentialCryptoError)) throw error;
    throw new ByoKeyRejectedError(
      `The key cannot be stored because the appliance's encryption key is not usable (${error.message}). ` +
        "Nothing was sent to the provider. Ask whoever deploys the appliance to set CREDENTIAL_ENCRYPTION_KEY.",
    );
  }
  if (options.probe ?? true) await probeByoApiKey(provider, key);

  const hint = key.slice(-4);
  const encrypted = encrypt(key);
  const at = new Date().toISOString();
  const acknowledgement = JSON.stringify({ by: actor, at, disclosureVersion: BYO_DISCLOSURE_VERSION });

  await inSerializableTransaction(async (tx) => {
    const existing = await tx.appSetting.findUnique({
      where: { key: byoSettingKey(provider, "apiKey") },
      select: { key: true },
    });
    const upsert = (field: ByoField, value: string) =>
      tx.appSetting.upsert({
        where: { key: byoSettingKey(provider, field) },
        create: { key: byoSettingKey(provider, field), value, updatedBy: actor },
        update: { value, updatedBy: actor },
      });
    await upsert("apiKey", encrypted);
    await upsert("keyHint", hint);
    await upsert("acknowledgement", acknowledgement);
    await appendByoKeyEvent(tx, provider, {
      action: existing ? "replaced" : "saved",
      by: actor,
      at,
      disclosureVersion: BYO_DISCLOSURE_VERSION,
    });
  });
}

type SettingsWriter = Pick<typeof prisma, "appSetting">;

/** Prisma's code for "this transaction lost to another one that ran at the same time; run it again". */
const TRANSACTION_CONFLICT = "P2034";

/**
 * Run the reads and writes of one save or removal as a serializable transaction, and once more
 * if the database refuses it because another one ran at the same moment.
 *
 * Why: the record of key changes is one row that is read, added to and written back. At the
 * database's default setting, two administrators saving at the same moment could both read the
 * same list and the second write would drop the first one's entry. "Serializable" makes the
 * database refuse one of the two instead; that one is run again and then sees the other's entry.
 * A second refusal is passed on as an error and nothing of that save is stored.
 */
async function inSerializableTransaction<T>(work: (tx: SettingsWriter) => Promise<T>): Promise<T> {
  const run = () => prisma.$transaction(work, { isolationLevel: "Serializable" });
  try {
    return await run();
  } catch (error) {
    if ((error as { code?: unknown }).code !== TRANSACTION_CONFLICT) throw error;
    return run();
  }
}

async function appendByoKeyEvent(tx: SettingsWriter, provider: ByoProvider, event: ByoKeyEvent): Promise<void> {
  const key = byoSettingKey(provider, "history");
  const row = await tx.appSetting.findUnique({ where: { key }, select: { value: true } });
  const events = [...parseByoKeyHistory(row?.value), event].slice(-BYO_HISTORY_LIMIT);
  const value = JSON.stringify(events);
  await tx.appSetting.upsert({
    where: { key },
    create: { key, value, updatedBy: event.by },
    update: { value, updatedBy: event.by },
  });
}

/**
 * Removes the key, its hint and its acknowledgement, and records who removed it and when.
 * A model override is kept for the next key. Returns false when there was no key to remove
 * (nothing is recorded then). Allowed in every AI mode, so a leftover key can always be removed.
 */
export async function clearByoApiKey(provider: ByoProvider, actor: string): Promise<boolean> {
  if (!actor) throw new Error("A key can only be removed by a signed-in administrator.");
  return inSerializableTransaction(async (tx) => {
    const removed = await tx.appSetting.deleteMany({
      where: { key: byoSettingKey(provider, "apiKey") },
    });
    await tx.appSetting.deleteMany({
      where: { key: { in: [byoSettingKey(provider, "keyHint"), byoSettingKey(provider, "acknowledgement")] } },
    });
    if (removed.count === 0) return false;
    await appendByoKeyEvent(tx, provider, { action: "removed", by: actor, at: new Date().toISOString() });
    return true;
  });
}

export async function setByoModel(
  provider: ByoProvider,
  model: string | null,
  updatedBy?: string,
): Promise<void> {
  const value = clean(model);
  const key = byoSettingKey(provider, "model");
  if (!value) {
    await prisma.appSetting.deleteMany({ where: { key } });
    return;
  }
  await prisma.appSetting.upsert({
    where: { key },
    create: { key, value, updatedBy },
    update: { value, updatedBy },
  });
}
