import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Security review 2026-12-18 (finding L5): the chat route had no rate limit, so one signed-in
// user could send questions (each a paid call to the AI engine) without limit.

const mocks = vi.hoisted(() => ({
  session: null as null | { user: { id: string } },
  engagement: null as null | { id: string; members: Array<{ userId: string }> },
}));

vi.mock("@/lib/auth", () => ({ auth: async () => mocks.session }));
vi.mock("@/lib/prisma", () => ({
  prisma: { engagement: { findUnique: async () => mocks.engagement } },
}));

import { CHAT_MAX_MESSAGE_CHARS, CHAT_MAX_MESSAGES } from "@/lib/chat-history";
import { POST } from "./route";

function ask(): Promise<Response> {
  return POST(
    new Request("http://localhost/api/engagements/eng-1/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: [{ role: "user", content: "What is risky?" }] }),
    }),
    { params: Promise.resolve({ id: "eng-1" }) },
  );
}

const fetchMock = vi.fn();

beforeEach(() => {
  vi.stubEnv("NETWORK_ASSESSMENT_API_INTERNAL_URL", "http://api.internal.test");
  vi.stubEnv("NETWORK_ASSESSMENT_API_TOKEN", "test-shared-token-not-a-secret");
  fetchMock.mockReset().mockImplementation(async () => Response.json({ answer: "ok" }));
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe("POST /api/engagements/[id]/chat", () => {
  it("answers 20 questions a minute from one user, then 429 without calling the backend", async () => {
    mocks.session = { user: { id: "rate-limited-user" } };
    mocks.engagement = { id: "eng-1", members: [{ userId: "rate-limited-user" }] };

    for (let i = 0; i < 20; i += 1) {
      expect((await ask()).status).toBe(200);
    }
    const refused = await ask();

    expect(refused.status).toBe(429);
    expect(refused.headers.get("retry-after")).toBe("60");
    expect((await refused.json()).error).toContain("Too many questions");
    expect(fetchMock).toHaveBeenCalledTimes(20);
  });

  it("counts each user separately", async () => {
    mocks.session = { user: { id: "another-user" } };
    mocks.engagement = { id: "eng-1", members: [{ userId: "another-user" }] };

    expect((await ask()).status).toBe(200);
  });

  it("still refuses a user who is not signed in or not a member, before the limit is counted", async () => {
    mocks.session = null;
    expect((await ask()).status).toBe(401);

    mocks.session = { user: { id: "outsider" } };
    mocks.engagement = { id: "eng-1", members: [{ userId: "someone-else" }] };
    for (let i = 0; i < 25; i += 1) {
      expect((await ask()).status).toBe(403);
    }
    expect(fetchMock).not.toHaveBeenCalled();
  });

  // Independent review 2026-12-18 (M-b): the API tier answers 503 with one plain sentence when the
  // stored key can no longer be decrypted. This route shortens a backend message to 220 characters,
  // so the sentence is kept under that and must arrive whole. The same text is pinned on the API
  // side in tests/unit/test_chat_byo_credentials.py.
  it("passes on, whole, the API's sentence for a stored key that can no longer be decrypted", async () => {
    const sentence =
      "The stored AI API key can no longer be decrypted because the appliance's encryption key " +
      "(CREDENTIAL_ENCRYPTION_KEY) was changed. An administrator must paste the API key again on the AI Engine page.";
    mocks.session = { user: { id: "key-problem-user" } };
    mocks.engagement = { id: "eng-1", members: [{ userId: "key-problem-user" }] };
    fetchMock.mockImplementation(async () => Response.json({ detail: sentence }, { status: 503 }));

    const res = await ask();

    expect(sentence.length).toBeLessThanOrEqual(220);
    expect(res.status).toBe(503);
    expect((await res.json()).error).toBe(sentence);
  });

  // The API reads only the last 30 messages of 4,000 characters and refuses a body over 1 MiB, so a
  // long conversation must be trimmed here, not refused there (TODO.md T-717).
  it("forwards only the history the API reads, so a long conversation stays under the body limit", async () => {
    mocks.session = { user: { id: "long-chat-user" } };
    mocks.engagement = { id: "eng-1", members: [{ userId: "long-chat-user" }] };
    const messages = Array.from({ length: 200 }, (_, i) => ({
      role: i % 2 === 0 ? "user" : "assistant",
      content: `${i}:` + "\u00e9".repeat(10_000),
    }));

    const res = await POST(
      new Request("http://localhost/api/engagements/eng-1/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages }),
      }),
      { params: Promise.resolve({ id: "eng-1" }) },
    );

    expect(res.status).toBe(200);
    const sent = JSON.parse(String(fetchMock.mock.calls[0][1].body)) as {
      messages: Array<{ role: string; content: string }>;
    };
    expect(sent.messages).toHaveLength(CHAT_MAX_MESSAGES);
    expect(sent.messages[0].content.startsWith("170:")).toBe(true);
    expect(sent.messages.every((m) => Array.from(m.content).length <= CHAT_MAX_MESSAGE_CHARS)).toBe(true);
    expect(new TextEncoder().encode(JSON.stringify(sent)).length).toBeLessThan(1024 * 1024);
  });
});
