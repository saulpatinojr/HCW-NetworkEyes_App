import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Security review 2026-12-18 (findings M1 and M3): the three server actions of the AI Engine
// page are the real check on who may change the engine or a key, and in which AI mode. The page
// only hides its forms; an action can be called without the page.

const mocks = vi.hoisted(() => ({
  session: null as null | { user: { id: string; role: string } },
  setByoApiKey: vi.fn(),
  clearByoApiKey: vi.fn(),
  revalidatePath: vi.fn(),
}));

vi.mock("@/lib/auth", () => ({ auth: async () => mocks.session }));
vi.mock("next/cache", () => ({ revalidatePath: mocks.revalidatePath }));
vi.mock("@/lib/prisma", () => ({ prisma: {} }));
vi.mock("@/lib/ai-byo-credentials", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/ai-byo-credentials")>()),
  setByoApiKey: mocks.setByoApiKey,
  clearByoApiKey: mocks.clearByoApiKey,
}));

import { ByoKeyRejectedError } from "@/lib/ai-byo-credentials";
import { BYO_DISCLOSURE_FIELD, BYO_DISCLOSURE_REQUIRED_MESSAGE } from "@/lib/ai-byo-disclosure";

import { clearByoApiKeyAction, setAiEngineAction, setByoApiKeyAction } from "./actions";

const FAKE_KEY = "sk-test-not-a-real-key-ABCD"; // pragma: allowlist secret
const ADMIN = { user: { id: "user-admin-1", role: "ADMIN" } };
const ANALYST = { user: { id: "user-analyst-1", role: "ANALYST" } };

function form(fields: Record<string, string>): FormData {
  const data = new FormData();
  for (const [name, value] of Object.entries(fields)) data.set(name, value);
  return data;
}

function saveForm(overrides: Record<string, string> = {}): FormData {
  return form({ provider: "anthropic", apiKey: FAKE_KEY, [BYO_DISCLOSURE_FIELD]: "on", ...overrides });
}

beforeEach(() => {
  mocks.session = ADMIN;
  mocks.setByoApiKey.mockReset().mockResolvedValue(undefined);
  mocks.clearByoApiKey.mockReset().mockResolvedValue(true);
  mocks.revalidatePath.mockReset();
  vi.stubEnv("NETWORK_ASSESSMENT_AI_MODE", "byo-api");
});

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("only an administrator may use the AI Engine actions", () => {
  it.each([
    ["nobody signed in", null, "Authentication required."],
    ["a signed-in user who is not an administrator", ANALYST, "Only admins can"],
  ])("refuses %s, for every action", async (_name, session, message) => {
    mocks.session = session;

    await expect(setByoApiKeyAction(null, saveForm())).rejects.toThrow(message);
    await expect(clearByoApiKeyAction(null, form({ provider: "anthropic" }))).rejects.toThrow(message);
    await expect(setAiEngineAction(form({ engine: "anthropic" }))).rejects.toThrow(message);

    expect(mocks.setByoApiKey).not.toHaveBeenCalled();
    expect(mocks.clearByoApiKey).not.toHaveBeenCalled();
    expect(mocks.revalidatePath).not.toHaveBeenCalled();
  });
});

describe("setByoApiKeyAction", () => {
  it("saves in byo-api mode, with the administrator's id and the acknowledgement", async () => {
    const result = await setByoApiKeyAction(null, saveForm());

    expect(result).toEqual({ success: "Key saved and verified." });
    expect(mocks.setByoApiKey).toHaveBeenCalledExactlyOnceWith("anthropic", FAKE_KEY, "user-admin-1", {
      disclosureAcknowledged: true,
    });
    expect(mocks.revalidatePath).toHaveBeenCalledWith("/admin/ai-engine");
    expect(JSON.stringify(result)).not.toContain(FAKE_KEY);
  });

  // Finding M1: the mode was checked only by the page, never by the action.
  it.each([
    ["saas", "saas"],
    ["unset", undefined],
    ["blank", ""],
    ["an unknown word", "byo"],
    ["another spelling", "BYO-API"],
  ])("refuses a key when the AI mode is %s", async (_name, mode) => {
    if (mode === undefined) vi.stubEnv("NETWORK_ASSESSMENT_AI_MODE", undefined as unknown as string);
    else vi.stubEnv("NETWORK_ASSESSMENT_AI_MODE", mode);

    const result = await setByoApiKeyAction(null, saveForm());

    expect(result?.error).toContain("Bring-your-own keys are switched off on this deployment");
    expect(result?.error).not.toContain(FAKE_KEY);
    expect(mocks.setByoApiKey).not.toHaveBeenCalled();
  });

  // The mode's older setting name needs no case here: the server copies an old name to the new one
  // when it starts (lib/legacy-env.ts, with its own test), and this action reads only the new name.

  // Owner decision 2026-12-18 (1): the tick box is checked on the server.
  it.each([
    ["missing", undefined],
    ["empty", ""],
    ["another value", "false"],
  ])("refuses when the acknowledgement is %s", async (_name, value) => {
    const data = saveForm();
    if (value === undefined) data.delete(BYO_DISCLOSURE_FIELD);
    else data.set(BYO_DISCLOSURE_FIELD, value);

    expect(await setByoApiKeyAction(null, data)).toEqual({ error: BYO_DISCLOSURE_REQUIRED_MESSAGE });
    expect(mocks.setByoApiKey).not.toHaveBeenCalled();
  });

  it("refuses an unknown provider and an empty key", async () => {
    expect(await setByoApiKeyAction(null, saveForm({ provider: "azure-openai" }))).toEqual({ error: "Invalid provider." });
    expect(await setByoApiKeyAction(null, saveForm({ apiKey: "   " }))).toEqual({ error: "Paste an API key first." });
    expect(mocks.setByoApiKey).not.toHaveBeenCalled();
  });

  it("shows a refusal from the key check as a message, and lets any other error through", async () => {
    mocks.setByoApiKey.mockRejectedValueOnce(new ByoKeyRejectedError("Anthropic Claude rejected this API key (HTTP 401)."));
    expect(await setByoApiKeyAction(null, saveForm())).toEqual({
      error: "Anthropic Claude rejected this API key (HTTP 401).",
    });
    expect(mocks.revalidatePath).not.toHaveBeenCalled();

    mocks.setByoApiKey.mockRejectedValueOnce(new Error("database is down"));
    await expect(setByoApiKeyAction(null, saveForm())).rejects.toThrow("database is down");
  });
});

describe("clearByoApiKeyAction", () => {
  it("removes the key and passes on who removed it", async () => {
    expect(await clearByoApiKeyAction(null, form({ provider: "openai" }))).toEqual({ success: "Key removed." });
    expect(mocks.clearByoApiKey).toHaveBeenCalledExactlyOnceWith("openai", "user-admin-1");
  });

  // Removing stays possible in saas mode, so a key left from an earlier byo-api deployment can go.
  it.each(["saas", ""])("still removes a key when the AI mode is '%s'", async (mode) => {
    vi.stubEnv("NETWORK_ASSESSMENT_AI_MODE", mode);

    expect(await clearByoApiKeyAction(null, form({ provider: "anthropic" }))).toEqual({ success: "Key removed." });
    expect(mocks.clearByoApiKey).toHaveBeenCalledExactlyOnceWith("anthropic", "user-admin-1");
  });

  it("says so when there was nothing to remove, and refuses an unknown provider", async () => {
    mocks.clearByoApiKey.mockResolvedValueOnce(false);
    expect(await clearByoApiKeyAction(null, form({ provider: "openai" }))).toEqual({
      success: "There was no key to remove.",
    });
    expect(await clearByoApiKeyAction(null, form({ provider: "bedrock" }))).toEqual({ error: "Invalid provider." });
  });
});
