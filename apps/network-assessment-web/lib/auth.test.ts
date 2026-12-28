import { Auth, type AuthConfig } from "@auth/core";
import { describe, expect, it, vi } from "vitest";

// next-auth loads Next.js server code that plain Node cannot. This keeps the configuration that lib/auth.ts gives it,
// and the test runs that configuration through @auth/core, which answers GET /api/auth/session.
const given = vi.hoisted(() => ({ config: undefined as unknown }));
vi.mock("next-auth", async () => ({
  customFetch: (await import("@auth/core")).customFetch,
  default: (config: unknown) => {
    given.config = config;
    return {};
  },
}));
vi.mock("@/lib/prisma", () => ({ prisma: {} }));

const UNUSED = ["createUser", "getUser", "getUserByEmail", "getUserByAccount", "updateUser", "linkAccount", "createSession"];

const TOKEN = crypto.randomUUID();
const EXPIRES = new Date(Date.now() + 29 * 24 * 60 * 60 * 1000);

/** The rows as Prisma returns them: every column, including the ones that must stay on the server. */
const user = {
  id: "user-1",
  name: "Ada Analyst",
  email: "ada@example.com",
  emailVerified: null,
  image: null,
  role: "REVIEWER",
  passwordHash: `stored-hash-${crypto.randomUUID()}`,
  isLocalAdmin: true,
  createdAt: new Date(),
  updatedAt: new Date(),
};
const session = { id: "session-1", sessionToken: TOKEN, userId: user.id, expires: EXPIRES };

async function getSession(cookie: string) {
  await import("@/lib/auth");
  const config = {
    ...(given.config as AuthConfig),
    basePath: "/api/auth",
    secret: crypto.randomUUID(),
    // Auth.js refuses an adapter for database sessions that lacks any of these, so the unused ones throw.
    adapter: {
      ...Object.fromEntries(UNUSED.map((name) => [name, async () => { throw new Error(`${name} was called`); }])),
      getSessionAndUser: async (token: string) => (token === TOKEN ? { session, user } : null),
      updateSession: async () => null,
      deleteSession: async () => undefined,
    } as unknown as AuthConfig["adapter"],
  };
  return Auth(new Request("http://localhost/api/auth/session", { headers: { cookie } }), config);
}

describe("GET /api/auth/session", () => {
  it("returns the fields that the app reads and nothing else from the stored rows", async () => {
    const response = await getSession(`authjs.session-token=${TOKEN}`);
    expect(response.status).toBe(200);
    const body = await response.text();
    expect(JSON.parse(body)).toEqual({
      expires: EXPIRES.toISOString(),
      user: { id: "user-1", name: "Ada Analyst", email: "ada@example.com", image: null, role: "REVIEWER" },
    });
    expect(body).not.toContain(TOKEN);
    expect(body).not.toContain(user.passwordHash);
  });

  it("returns no session for an unknown token", async () => {
    const response = await getSession(`authjs.session-token=${crypto.randomUUID()}`);
    expect(await response.json()).toBeNull();
  });
});
