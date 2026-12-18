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
});
