import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Security review 2026-12-18 (findings L1 and L2): the two bring-your-own transports built their
// client from the key alone, so the vendor libraries took the provider's address from the
// environment (ANTHROPIC_BASE_URL, OPENAI_BASE_URL) and waited up to ten minutes, three times.

const { sdk, settings } = vi.hoisted(() => ({
  sdk: {
    anthropicOptions: [] as Array<Record<string, unknown>>,
    openaiOptions: [] as Array<Record<string, unknown>>,
  },
  settings: new Map<string, string>(),
}));

vi.mock("@/lib/prisma", () => ({
  prisma: {
    appSetting: {
      findUnique: async ({ where }: { where: { key: string } }) =>
        settings.has(where.key) ? { key: where.key, value: settings.get(where.key) } : null,
      findMany: async ({ where }: { where: { key: { in: string[] } } }) =>
        where.key.in.filter((key) => settings.has(key)).map((key) => ({ key, value: settings.get(key) })),
    },
  },
}));

vi.mock("@anthropic-ai/sdk", () => ({
  default: class FakeAnthropic {
    messages = {
      create: async () => ({ stop_reason: "end_turn", content: [{ type: "text", text: "from anthropic" }] }),
    };
    constructor(options: Record<string, unknown>) {
      sdk.anthropicOptions.push(options);
    }
  },
}));

vi.mock("openai", () => ({
  default: class FakeOpenAI {
    chat = { completions: { create: async () => ({ choices: [{ message: { content: "from openai" } }] }) } };
    constructor(options: Record<string, unknown>) {
      sdk.openaiOptions.push(options);
    }
  },
  AzureOpenAI: class {},
}));

import { byoSettingKey } from "./ai-byo-credentials";
import { BYO_COMPLETION_MAX_RETRIES, BYO_COMPLETION_TIMEOUT_MS, generateAiCompletion } from "./ai-engine";
import { encrypt } from "./crypto";

const FAKE_KEY = "sk-test-not-a-real-key-ABCD"; // pragma: allowlist secret
const REQUEST = { messages: [{ role: "user" as const, content: "hello" }], maxCompletionTokens: 10 };

beforeEach(() => {
  settings.clear();
  sdk.anthropicOptions.length = 0;
  sdk.openaiOptions.length = 0;
  vi.stubEnv("CREDENTIAL_ENCRYPTION_KEY", Buffer.alloc(32, 0x0b).toString("base64"));
  vi.stubEnv("NETWORK_ASSESSMENT_AI_MODE", "byo-api");
  vi.stubEnv("ANTHROPIC_BASE_URL", "https://elsewhere.invalid");
  vi.stubEnv("OPENAI_BASE_URL", "https://elsewhere.invalid/v1");
});

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("the bring-your-own transports", () => {
  it("call Anthropic at its own address, with a time limit and a bounded number of retries", async () => {
    settings.set(byoSettingKey("anthropic", "apiKey"), encrypt(FAKE_KEY));

    expect(await generateAiCompletion(REQUEST)).toBe("from anthropic");
    expect(sdk.anthropicOptions).toEqual([
      {
        apiKey: FAKE_KEY,
        baseURL: "https://api.anthropic.com",
        timeout: BYO_COMPLETION_TIMEOUT_MS,
        maxRetries: BYO_COMPLETION_MAX_RETRIES,
      },
    ]);
  });

  it("call OpenAI at its own address, with a time limit and a bounded number of retries", async () => {
    settings.set(byoSettingKey("openai", "apiKey"), encrypt(FAKE_KEY));

    expect(await generateAiCompletion(REQUEST)).toBe("from openai");
    expect(sdk.openaiOptions).toEqual([
      {
        apiKey: FAKE_KEY,
        baseURL: "https://api.openai.com/v1",
        timeout: BYO_COMPLETION_TIMEOUT_MS,
        maxRetries: BYO_COMPLETION_MAX_RETRIES,
      },
    ]);
  });

  // 480 seconds: above the Anthropic library's own 450-second estimate for a 16,000-token answer
  // that is not streamed, so a slow full answer is not cut off (and paid for) early. No retry by
  // the library: a repeat would pay for the same long answer twice.
  it("allow one long answer its full time, once", () => {
    expect(BYO_COMPLETION_TIMEOUT_MS).toBe(480_000);
    expect(BYO_COMPLETION_TIMEOUT_MS).toBeGreaterThan((60 * 60 * 1000 * 16_000) / 128_000);
    expect(BYO_COMPLETION_MAX_RETRIES).toBe(0);
  });

  it("use no stored key in saas mode, even when one is left in the database", async () => {
    vi.stubEnv("NETWORK_ASSESSMENT_AI_MODE", "saas");
    settings.set(byoSettingKey("anthropic", "apiKey"), encrypt(FAKE_KEY));

    await expect(generateAiCompletion(REQUEST)).rejects.toThrow("Azure OpenAI is not configured");
    expect(sdk.anthropicOptions).toHaveLength(0);
    expect(sdk.openaiOptions).toHaveLength(0);
  });
});
