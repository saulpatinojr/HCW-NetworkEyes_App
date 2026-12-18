import { beforeEach, describe, expect, it, vi } from "vitest";

// Owner decision 2026-12-18 (2): the AI Engine page is for administrators only, enforced on the
// server. Before, every signed-in user was shown the engine settings and the last four
// characters of each key. This test holds that nothing is read for anyone else.

const mocks = vi.hoisted(() => ({
  session: null as null | { user: { id: string; role: string } },
  getAiEngineDashboardState: vi.fn(),
  getByoCredentialPresence: vi.fn(),
  getByoKeyHistory: vi.fn(),
  findUsers: vi.fn(),
}));

vi.mock("@/lib/auth", () => ({ auth: async () => mocks.session }));
vi.mock("next/cache", () => ({ revalidatePath: vi.fn() }));
vi.mock("@/lib/prisma", () => ({ prisma: { user: { findMany: mocks.findUsers } } }));
vi.mock("@/lib/ai-engine", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/ai-engine")>()),
  getAiEngineDashboardState: mocks.getAiEngineDashboardState,
}));
vi.mock("@/lib/ai-byo-credentials", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/ai-byo-credentials")>()),
  getByoCredentialPresence: mocks.getByoCredentialPresence,
  getByoKeyHistory: mocks.getByoKeyHistory,
}));

import { emptyByoPresence } from "@/lib/ai-byo-credentials";
import {
  BYO_DISCLOSURE_CATCH_ALL,
  BYO_DISCLOSURE_ITEMS,
  BYO_DISCLOSURE_OTHER_DESTINATIONS,
  BYO_DISCLOSURE_OUTRO,
} from "@/lib/ai-byo-disclosure";

import AiEnginePage from "./page";

/** Every piece of text in a rendered tree, without a browser: walks elements and calls plain function components. */
function textOf(node: unknown): string {
  if (node === null || node === undefined || typeof node === "boolean") return "";
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(textOf).join(" ");
  const element = node as { type?: unknown; props?: Record<string, unknown> };
  if (!element.props) return "";
  if (typeof element.type === "function") {
    try {
      return textOf((element.type as (props: unknown) => unknown)(element.props));
    } catch {
      return ""; // a client component that needs a browser; its text is not what this test reads
    }
  }
  return textOf(element.props.children);
}

const BYO_STATE = {
  mode: "byo-api",
  cloud: "azure",
  saasEngine: "azure-openai",
  activeEngine: null,
  defaultEngine: "anthropic",
  engines: [],
  byo: emptyByoPresence(),
  byoToggleEnabled: false,
  mcpServers: [],
};

beforeEach(() => {
  mocks.getAiEngineDashboardState.mockReset().mockResolvedValue(BYO_STATE);
  mocks.getByoCredentialPresence.mockReset().mockResolvedValue(emptyByoPresence());
  mocks.getByoKeyHistory.mockReset().mockResolvedValue({ anthropic: [], openai: [] });
  mocks.findUsers.mockReset().mockResolvedValue([]);
});

describe("the AI Engine page is for administrators only", () => {
  it.each([
    ["an analyst", { user: { id: "u1", role: "ANALYST" } }],
    ["a viewer", { user: { id: "u2", role: "VIEWER" } }],
    ["nobody", null],
  ])("shows %s a short notice and reads no engine setting, key hint or record", async (_name, session) => {
    mocks.session = session;

    const text = textOf(await AiEnginePage());

    expect(text).toContain("This page is for administrators only.");
    expect(mocks.getAiEngineDashboardState).not.toHaveBeenCalled();
    expect(mocks.getByoCredentialPresence).not.toHaveBeenCalled();
    expect(mocks.getByoKeyHistory).not.toHaveBeenCalled();
  });

  it("shows an administrator in byo-api mode what leaves the appliance, and the record with names", async () => {
    mocks.session = { user: { id: "admin-1", role: "ADMIN" } };
    mocks.getByoKeyHistory.mockResolvedValue({
      anthropic: [{ action: "saved", by: "admin-1", at: "2026-12-18T10:00:00.000Z", disclosureVersion: "2026-12-18" }],
      openai: [{ action: "removed", by: "admin-gone", at: "2026-12-18T11:00:00.000Z" }],
    });
    mocks.findUsers.mockResolvedValue([{ id: "admin-1", email: "admin@example.com", name: null }]);

    const text = textOf(await AiEnginePage());

    expect(text).toContain("What leaves this appliance");
    for (const item of BYO_DISCLOSURE_ITEMS) expect(text).toContain(item);
    expect(text).toContain(BYO_DISCLOSURE_CATCH_ALL);
    expect(text).toContain(BYO_DISCLOSURE_OUTRO);
    expect(text).toContain(BYO_DISCLOSURE_OTHER_DESTINATIONS);
    expect(text).toContain("Record of key changes");
    expect(text).toContain("admin@example.com");
    expect(text).toContain("admin-gone"); // a user who no longer exists is shown by id
    expect(text).not.toContain("This page is for administrators only.");
  });

  it("does not show the disclosure in saas mode, and offers to remove a key left over from byo-api", async () => {
    mocks.session = { user: { id: "admin-1", role: "ADMIN" } };
    mocks.getAiEngineDashboardState.mockResolvedValue({ ...BYO_STATE, mode: "saas" });
    mocks.getByoCredentialPresence.mockResolvedValue({
      ...emptyByoPresence(),
      openai: { configured: true, hint: "WXYZ", model: null },
    });

    const text = textOf(await AiEnginePage());

    expect(text).not.toContain("What leaves this appliance");
    expect(text).toContain("Stored keys that are not in use");
    expect(text).toContain("WXYZ");
  });
});
