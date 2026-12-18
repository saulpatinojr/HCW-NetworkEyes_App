import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Security review 2026-12-18 (finding M3): the code that checks, stores, reads back and removes a
// bring-your-own AI key had no tests. Nothing here talks to a provider or a database: the two
// vendor libraries and the database client are stand-ins, and every key is an obvious fake.

const { store, sdk, tx } = vi.hoisted(() => ({
  store: new Map<string, { value: string; updatedBy?: string | null }>(),
  tx: { options: [] as unknown[], failures: [] as unknown[] },
  sdk: {
    anthropicOptions: [] as Array<Record<string, unknown>>,
    openaiOptions: [] as Array<Record<string, unknown>>,
    listError: null as unknown,
    listCalls: 0,
  },
}));

vi.mock("@/lib/prisma", () => {
  const appSetting = {
    findUnique: async ({ where }: { where: { key: string } }) => {
      const row = store.get(where.key);
      return row ? { key: where.key, value: row.value } : null;
    },
    findMany: async ({ where }: { where: { key: { in: string[] } } }) =>
      where.key.in.filter((key) => store.has(key)).map((key) => ({ key, value: store.get(key)!.value })),
    upsert: async ({
      where,
      create,
      update,
    }: {
      where: { key: string };
      create: { value: string; updatedBy?: string };
      update: { value: string; updatedBy?: string };
    }) => {
      const next = store.has(where.key) ? update : create;
      store.set(where.key, { value: next.value, updatedBy: next.updatedBy });
      return { key: where.key, value: next.value };
    },
    deleteMany: async ({ where }: { where: { key: string | { in: string[] } } }) => {
      const keys = typeof where.key === "string" ? [where.key] : where.key.in;
      let count = 0;
      for (const key of keys) if (store.delete(key)) count += 1;
      return { count };
    },
  };
  const prisma = {
    appSetting,
    // Like the real one: nothing a failed transaction wrote is kept.
    $transaction: async (work: (tx: { appSetting: typeof appSetting }) => unknown, options?: unknown) => {
      tx.options.push(options);
      const before = new Map(store);
      try {
        const failure = tx.failures.shift();
        const result = await work({ appSetting });
        if (failure) throw failure;
        return result;
      } catch (error) {
        store.clear();
        for (const [key, value] of before) store.set(key, value);
        throw error;
      }
    },
  };
  return { prisma };
});

vi.mock("@anthropic-ai/sdk", () => ({
  default: class FakeAnthropic {
    models = {
      list: async () => {
        sdk.listCalls += 1;
        if (sdk.listError) throw sdk.listError;
        return { data: [] };
      },
    };
    constructor(options: Record<string, unknown>) {
      sdk.anthropicOptions.push(options);
    }
  },
}));

vi.mock("openai", () => ({
  default: class FakeOpenAI {
    models = {
      list: async () => {
        sdk.listCalls += 1;
        if (sdk.listError) throw sdk.listError;
        return { data: [] };
      },
    };
    constructor(options: Record<string, unknown>) {
      sdk.openaiOptions.push(options);
    }
  },
}));

import {
  BYO_HISTORY_LIMIT,
  BYO_KEY_PROBE_TIMEOUT_MS,
  BYO_MODE_OFF_MESSAGE,
  BYO_PROVIDER_BASE_URLS,
  ByoKeyRejectedError,
  ByoKeyUndecryptableError,
  byoKeyProblemMessage,
  byoSettingKey,
  clearByoApiKey,
  getByoCredentialPresence,
  getByoKeyHistory,
  getDecryptedByoApiKey,
  parseByoKeyHistory,
  probeByoApiKey,
  setByoApiKey,
} from "./ai-byo-credentials";
import { BYO_DISCLOSURE_REQUIRED_MESSAGE, BYO_DISCLOSURE_VERSION } from "./ai-byo-disclosure";
import { AiEngineUnavailableError } from "./ai-engine-rules";

const FAKE_KEY = "sk-test-not-a-real-key-ABCD"; // pragma: allowlist secret
const OTHER_FAKE_KEY = "sk-test-not-a-real-key-WXYZ"; // pragma: allowlist secret
const ENCRYPTION_KEY = Buffer.alloc(32, 0x0b).toString("base64"); // a fixture, not a secret
const ADMIN = "user-admin-1";
const ACKNOWLEDGED = { disclosureAcknowledged: true } as const;

function everythingStored(): string {
  return JSON.stringify([...store.entries()]);
}

beforeEach(() => {
  store.clear();
  sdk.anthropicOptions.length = 0;
  sdk.openaiOptions.length = 0;
  sdk.listError = null;
  sdk.listCalls = 0;
  tx.options.length = 0;
  tx.failures.length = 0;
  vi.stubEnv("CREDENTIAL_ENCRYPTION_KEY", ENCRYPTION_KEY);
  vi.stubEnv("NETWORK_ASSESSMENT_AI_MODE", "byo-api");
});

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("probeByoApiKey (the check of a pasted key against its provider)", () => {
  it("builds the client with the provider's own address, a time limit and no retries", async () => {
    await probeByoApiKey("anthropic", FAKE_KEY);
    await probeByoApiKey("openai", FAKE_KEY);

    expect(sdk.anthropicOptions).toEqual([
      { apiKey: FAKE_KEY, baseURL: "https://api.anthropic.com", maxRetries: 0, timeout: BYO_KEY_PROBE_TIMEOUT_MS },
    ]);
    expect(sdk.openaiOptions).toEqual([
      { apiKey: FAKE_KEY, baseURL: "https://api.openai.com/v1", maxRetries: 0, timeout: BYO_KEY_PROBE_TIMEOUT_MS },
    ]);
    expect(BYO_KEY_PROBE_TIMEOUT_MS).toBe(10_000);
  });

  // Finding L1: the vendor libraries read these two variables when no address is passed.
  it("ignores ANTHROPIC_BASE_URL and OPENAI_BASE_URL from the environment", async () => {
    vi.stubEnv("ANTHROPIC_BASE_URL", "https://elsewhere.invalid");
    vi.stubEnv("OPENAI_BASE_URL", "https://elsewhere.invalid/v1");

    await probeByoApiKey("anthropic", FAKE_KEY);
    await probeByoApiKey("openai", FAKE_KEY);

    expect(sdk.anthropicOptions[0].baseURL).toBe(BYO_PROVIDER_BASE_URLS.anthropic);
    expect(sdk.openaiOptions[0].baseURL).toBe(BYO_PROVIDER_BASE_URLS.openai);
  });

  it.each([401, 403])("reports a key the provider refuses (HTTP %i) without repeating the key or the provider's text", async (status) => {
    sdk.listError = Object.assign(new Error(`provider said: bad key ${FAKE_KEY}`), { status });

    const error = await probeByoApiKey("anthropic", FAKE_KEY).catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ByoKeyRejectedError);
    expect((error as Error).message).toBe(`Anthropic Claude rejected this API key (HTTP ${status}).`);
    expect((error as Error).message).not.toContain(FAKE_KEY);
  });

  it("reports any other failure as 'could not verify', with the status when there is one", async () => {
    sdk.listError = Object.assign(new Error(`upstream detail ${FAKE_KEY}`), { status: 500 });
    const withStatus = (await probeByoApiKey("openai", FAKE_KEY).catch((e: unknown) => e)) as Error;
    expect(withStatus).toBeInstanceOf(ByoKeyRejectedError);
    expect(withStatus.message).toBe("Could not verify the OpenAI key (HTTP 500). Check egress to the provider and try again.");

    sdk.listError = new Error(`connect timeout ${FAKE_KEY}`);
    const withoutStatus = (await probeByoApiKey("openai", FAKE_KEY).catch((e: unknown) => e)) as Error;
    expect(withoutStatus.message).toBe("Could not verify the OpenAI key. Check egress to the provider and try again.");
    expect(withoutStatus.message).not.toContain(FAKE_KEY);
  });
});

describe("setByoApiKey", () => {
  it("stores the key encrypted, with its last four characters, the acknowledgement and a record", async () => {
    await setByoApiKey("anthropic", `  ${FAKE_KEY}  `, ADMIN, ACKNOWLEDGED);

    const blob = store.get(byoSettingKey("anthropic", "apiKey"))!.value;
    expect(blob.split(":")).toHaveLength(3);
    expect(blob).not.toContain(FAKE_KEY);
    expect(store.get(byoSettingKey("anthropic", "keyHint"))!.value).toBe("ABCD");
    expect(store.get(byoSettingKey("anthropic", "apiKey"))!.updatedBy).toBe(ADMIN);

    const acknowledgement = JSON.parse(store.get(byoSettingKey("anthropic", "acknowledgement"))!.value);
    expect(acknowledgement.by).toBe(ADMIN);
    expect(acknowledgement.disclosureVersion).toBe(BYO_DISCLOSURE_VERSION);
    expect(Number.isNaN(Date.parse(acknowledgement.at))).toBe(false);

    const history = await getByoKeyHistory();
    expect(history.anthropic).toHaveLength(1);
    expect(history.anthropic[0]).toMatchObject({ action: "saved", by: ADMIN, disclosureVersion: BYO_DISCLOSURE_VERSION });
    expect(history.openai).toEqual([]);

    // The full key is in the database only in encrypted form.
    expect(everythingStored()).not.toContain(FAKE_KEY);
    expect(await getDecryptedByoApiKey("anthropic")).toBe(FAKE_KEY);
  });

  it("records a second save as 'replaced'", async () => {
    await setByoApiKey("openai", FAKE_KEY, ADMIN, ACKNOWLEDGED);
    await setByoApiKey("openai", OTHER_FAKE_KEY, "user-admin-2", ACKNOWLEDGED);

    const history = await getByoKeyHistory();
    expect(history.openai.map((event) => [event.action, event.by])).toEqual([
      ["saved", ADMIN],
      ["replaced", "user-admin-2"],
    ]);
    expect(store.get(byoSettingKey("openai", "keyHint"))!.value).toBe("WXYZ");
    expect(await getDecryptedByoApiKey("openai")).toBe(OTHER_FAKE_KEY);
  });

  // Owner decision 2026-12-18 (1): the tick is enforced below the form and below the action.
  it.each([false, undefined, "on", 1])("refuses without the acknowledgement (%s) before anything is sent or stored", async (value) => {
    const error = await setByoApiKey("anthropic", FAKE_KEY, ADMIN, {
      disclosureAcknowledged: value as unknown as boolean,
    }).catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ByoKeyRejectedError);
    expect((error as Error).message).toBe(BYO_DISCLOSURE_REQUIRED_MESSAGE);
    expect(sdk.listCalls).toBe(0);
    expect(store.size).toBe(0);
  });

  // Finding L11: the key used to be sent to the provider first and lost when encryption failed.
  it.each([
    ["missing", undefined],
    ["malformed", "not-base64!!"],
    ["too short", Buffer.alloc(16, 1).toString("base64")],
  ])("refuses when the encryption key is %s, before the pasted key is sent to the provider", async (_name, value) => {
    if (value === undefined) vi.stubEnv("CREDENTIAL_ENCRYPTION_KEY", "");
    else vi.stubEnv("CREDENTIAL_ENCRYPTION_KEY", value);

    const error = (await setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED).catch((e: unknown) => e)) as Error;

    expect(error).toBeInstanceOf(ByoKeyRejectedError);
    expect(error.message).toContain("Nothing was sent to the provider");
    expect(error.message).not.toContain(FAKE_KEY);
    if (value) expect(error.message).not.toContain(value);
    expect(sdk.anthropicOptions).toHaveLength(0);
    expect(sdk.listCalls).toBe(0);
    expect(store.size).toBe(0);
  });

  it("stores nothing when the provider refuses the key", async () => {
    sdk.listError = Object.assign(new Error("unauthorized"), { status: 401 });

    await expect(setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED)).rejects.toBeInstanceOf(ByoKeyRejectedError);

    expect(store.size).toBe(0);
  });

  it("refuses an empty key and a missing administrator", async () => {
    await expect(setByoApiKey("anthropic", "   ", ADMIN, ACKNOWLEDGED)).rejects.toThrow("API key must not be empty.");
    await expect(setByoApiKey("anthropic", FAKE_KEY, "", ACKNOWLEDGED)).rejects.toThrow("signed-in administrator");
    expect(sdk.listCalls).toBe(0);
    expect(store.size).toBe(0);
  });

  // Independent review 2026-12-18 (Low 3): the mode is checked here too, not only in the action,
  // so a caller added later cannot save a key on a deployment that is not in bring-your-own mode.
  it.each([
    ["saas", "saas"],
    ["blank", ""],
    ["an unknown word", "byo"],
  ])("refuses when the AI mode is %s, before anything is sent or stored", async (_name, mode) => {
    vi.stubEnv("NETWORK_ASSESSMENT_AI_MODE", mode);

    const error = (await setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED).catch((e: unknown) => e)) as Error;

    expect(error).toBeInstanceOf(ByoKeyRejectedError);
    expect(error.message).toBe(BYO_MODE_OFF_MESSAGE);
    expect(sdk.listCalls).toBe(0);
    expect(store.size).toBe(0);
  });

  it("keeps only the newest records", async () => {
    for (let i = 0; i < BYO_HISTORY_LIMIT + 3; i += 1) {
      await setByoApiKey("anthropic", FAKE_KEY, `user-${i}`, { disclosureAcknowledged: true, probe: false });
    }
    const history = await getByoKeyHistory();
    expect(history.anthropic).toHaveLength(BYO_HISTORY_LIMIT);
    expect(history.anthropic.at(-1)!.by).toBe(`user-${BYO_HISTORY_LIMIT + 2}`);
    expect(history.anthropic[0].by).toBe("user-3");
  });
});

// Independent review 2026-12-18 (Low 1): the record is one row that is read, added to and written
// back, so two saves at the same moment could lose an entry. What is tested here, with a stand-in
// for the database: that each save and removal asks for a serializable transaction, and that one
// the database refuses as a conflict is run once more. What is NOT tested: that a real database
// refuses one of two saves that overlap. That needs a real PostgreSQL and is not in this suite.
describe("saving and removing under a serializable transaction", () => {
  const conflict = () => Object.assign(new Error("write conflict"), { code: "P2034" });

  it("asks the database for a serializable transaction on every save and removal", async () => {
    await setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED);
    await clearByoApiKey("anthropic", ADMIN);

    expect(tx.options).toEqual([{ isolationLevel: "Serializable" }, { isolationLevel: "Serializable" }]);
  });

  it("runs a save again, once, when the database reports a conflict, and records it once", async () => {
    tx.failures.push(conflict());

    await setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED);

    expect(tx.options).toHaveLength(2);
    const history = await getByoKeyHistory();
    expect(history.anthropic.map((event) => event.action)).toEqual(["saved"]);
    expect(await getDecryptedByoApiKey("anthropic")).toBe(FAKE_KEY);
  });

  it("gives up after a second conflict and stores nothing", async () => {
    tx.failures.push(conflict(), conflict());

    await expect(setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED)).rejects.toThrow("write conflict");

    expect(tx.options).toHaveLength(2);
    expect(store.size).toBe(0);
  });

  it("does not repeat a transaction that failed for another reason", async () => {
    tx.failures.push(new Error("database is down"));

    await expect(clearByoApiKey("openai", ADMIN)).rejects.toThrow("database is down");

    expect(tx.options).toHaveLength(1);
  });
});

describe("clearByoApiKey", () => {
  it("removes the key, its hint and its acknowledgement, keeps the model, and records who removed it", async () => {
    await setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED);
    store.set(byoSettingKey("anthropic", "model"), { value: "claude-test-model" });

    expect(await clearByoApiKey("anthropic", "user-admin-2")).toBe(true);

    expect(store.has(byoSettingKey("anthropic", "apiKey"))).toBe(false);
    expect(store.has(byoSettingKey("anthropic", "keyHint"))).toBe(false);
    expect(store.has(byoSettingKey("anthropic", "acknowledgement"))).toBe(false);
    expect(store.get(byoSettingKey("anthropic", "model"))!.value).toBe("claude-test-model");

    const history = await getByoKeyHistory();
    expect(history.anthropic.map((event) => [event.action, event.by])).toEqual([
      ["saved", ADMIN],
      ["removed", "user-admin-2"],
    ]);
    expect(await getDecryptedByoApiKey("anthropic")).toBeNull();
  });

  it("records nothing when there was no key", async () => {
    expect(await clearByoApiKey("openai", ADMIN)).toBe(false);
    expect(store.size).toBe(0);
  });

  it("needs a signed-in administrator", async () => {
    await expect(clearByoApiKey("openai", "")).rejects.toThrow("signed-in administrator");
  });
});

describe("what the admin page is given", () => {
  it("is presence, the last four characters and the model: never the key or the encrypted value", async () => {
    await setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED);

    const presence = await getByoCredentialPresence();

    expect(presence).toEqual({
      anthropic: { configured: true, hint: "ABCD", model: null },
      openai: { configured: false, hint: null, model: null },
    });
    const shown = JSON.stringify([presence, await getByoKeyHistory()]);
    expect(shown).not.toContain(FAKE_KEY);
    expect(shown).not.toContain(store.get(byoSettingKey("anthropic", "apiKey"))!.value);
  });

  it("reads a damaged history value as an empty or partial record, never an error", () => {
    expect(parseByoKeyHistory(null)).toEqual([]);
    expect(parseByoKeyHistory("not json")).toEqual([]);
    expect(parseByoKeyHistory('{"action":"saved"}')).toEqual([]);
    expect(
      parseByoKeyHistory(
        JSON.stringify([
          { action: "saved", by: "u1", at: "2026-12-18T00:00:00.000Z" },
          { action: "exported", by: "u1", at: "2026-12-18T00:00:00.000Z" },
          { action: "removed", by: 7, at: "2026-12-18T00:00:00.000Z" },
          null,
        ]),
      ),
    ).toEqual([{ action: "saved", by: "u1", at: "2026-12-18T00:00:00.000Z" }]);
  });
});

describe("getDecryptedByoApiKey", () => {
  it("is null when no key is stored", async () => {
    expect(await getDecryptedByoApiKey("openai")).toBeNull();
  });

  // Owner decision 2026-12-18 (4): changing CREDENTIAL_ENCRYPTION_KEY fails closed, in plain words.
  it("fails closed with a fixed sentence when the encryption key was changed", async () => {
    await setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED);
    vi.stubEnv("CREDENTIAL_ENCRYPTION_KEY", Buffer.alloc(32, 0x0c).toString("base64"));

    const error = (await getDecryptedByoApiKey("anthropic").catch((e: unknown) => e)) as Error;

    expect(error).toBeInstanceOf(ByoKeyUndecryptableError);
    expect(error).toBeInstanceOf(AiEngineUnavailableError);
    expect(error.message).toBe(
      "The stored Anthropic Claude API key can no longer be decrypted. This happens when the appliance's encryption key " +
        "(CREDENTIAL_ENCRYPTION_KEY) was changed after the API key was saved. An administrator must paste the API key again on the AI Engine page.",
    );
    expect(error.message).not.toContain(FAKE_KEY);
  });

  it("names the setting, never its value, when the encryption key is missing", async () => {
    await setByoApiKey("openai", FAKE_KEY, ADMIN, ACKNOWLEDGED);
    vi.stubEnv("CREDENTIAL_ENCRYPTION_KEY", "");

    const error = (await getDecryptedByoApiKey("openai").catch((e: unknown) => e)) as Error;

    expect(error).toBeInstanceOf(ByoKeyUndecryptableError);
    expect(error.message).toBe("The stored OpenAI API key cannot be read: CREDENTIAL_ENCRYPTION_KEY is not set.");
  });

  // Independent review 2026-12-18 (M-b): this is the one check a catch block uses to decide that an
  // error's own text may be shown to the user.
  it("offers its sentence to callers through byoKeyProblemMessage, and no other error's text", async () => {
    await setByoApiKey("anthropic", FAKE_KEY, ADMIN, ACKNOWLEDGED);
    vi.stubEnv("CREDENTIAL_ENCRYPTION_KEY", Buffer.alloc(32, 0x0c).toString("base64"));
    const error = await getDecryptedByoApiKey("anthropic").catch((e: unknown) => e);

    expect(byoKeyProblemMessage(error)).toBe((error as Error).message);
    expect(byoKeyProblemMessage(new Error("provider text"))).toBeNull();
    expect(byoKeyProblemMessage(new AiEngineUnavailableError("no key configured"))).toBeNull();
    expect(byoKeyProblemMessage("The stored key can no longer be decrypted")).toBeNull();
    expect(byoKeyProblemMessage(undefined)).toBeNull();
  });
});
