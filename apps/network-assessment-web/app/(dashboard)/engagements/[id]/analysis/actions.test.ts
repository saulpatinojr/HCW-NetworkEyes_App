import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Independent review 2026-12-18. Two things are held here, at a real call site:
//  M-b  when the stored bring-your-own key can no longer be decrypted (the appliance's encryption
//       key was changed), the user is shown that fixed sentence, not a generic failure;
//  M-c  a failed AI call logs the error's class and HTTP status only, never the provider's text.

const mocks = vi.hoisted(() => ({
  analyzeEngagement: vi.fn(),
  createMany: vi.fn(),
}));

vi.mock("@/lib/auth", () => ({ auth: async () => ({ user: { id: "user-1" } }) }));
vi.mock("next/cache", () => ({ revalidatePath: vi.fn() }));
vi.mock("@/lib/openai", () => ({ analyzeEngagement: mocks.analyzeEngagement }));
vi.mock("@/lib/prisma", () => ({
  prisma: {
    engagementMember: { findUnique: async () => ({ userId: "user-1" }) },
    ingestedDocument: { findMany: async () => [] },
    finding: { findMany: async () => [], createMany: mocks.createMany, deleteMany: async () => ({ count: 0 }) },
    discoveryJob: { findFirst: async () => ({ topologyJson: '{"subscriptions":[]}' }) },
    engagement: { update: async () => ({}) },
  },
}));

import { ByoKeyUndecryptableError, undecryptableKeyMessage } from "@/lib/ai-byo-credentials";

import { runAllAnalysis, runAnalysis } from "./actions";

const PROVIDER_TEXT = "invalid x-api-key sk-test-...ABCD; prompt mentioned vnet-hub 10.0.0.0/16"; // pragma: allowlist secret

class AuthenticationError extends Error {
  status = 401;
}

function form(): FormData {
  const data = new FormData();
  data.set("engagementId", "eng-1");
  return data;
}

let logged: ReturnType<typeof vi.spyOn>;

beforeEach(() => {
  mocks.analyzeEngagement.mockReset();
  mocks.createMany.mockReset();
  logged = vi.spyOn(console, "error").mockImplementation(() => {});
});

afterEach(() => {
  vi.restoreAllMocks();
});

function everythingLogged(): string {
  return JSON.stringify(logged.mock.calls);
}

describe("runAnalysis when the AI call fails", () => {
  it("shows the fixed sentence when the stored key can no longer be decrypted", async () => {
    mocks.analyzeEngagement.mockRejectedValue(new ByoKeyUndecryptableError(undecryptableKeyMessage("anthropic")));

    const result = await runAnalysis(null, form());

    expect(result).toEqual({
      error:
        "The stored Anthropic Claude API key can no longer be decrypted. This happens when the appliance's encryption key " +
        "(CREDENTIAL_ENCRYPTION_KEY) was changed after the API key was saved. An administrator must paste the API key again on the AI Engine page.",
    });
    expect(logged).toHaveBeenCalledExactlyOnceWith("[runAnalysis][error]", { errorClass: "ByoKeyUndecryptableError" });
  });

  it("shows a generic sentence for a provider error, and logs its class and status only", async () => {
    mocks.analyzeEngagement.mockRejectedValue(new AuthenticationError(PROVIDER_TEXT));

    const result = await runAnalysis(null, form());

    expect(result.error).toMatch(/^AI analysis failed/);
    expect(result.error).not.toContain("sk-test");
    expect(result.error).not.toContain("vnet-hub");
    expect(logged).toHaveBeenCalledExactlyOnceWith("[runAnalysis][error]", {
      errorClass: "AuthenticationError",
      status: 401,
    });
    expect(everythingLogged()).not.toContain("sk-test");
    expect(everythingLogged()).not.toContain("vnet-hub");
  });

  it("never shows the text of an ordinary error, whatever it says", async () => {
    mocks.analyzeEngagement.mockRejectedValue(new Error(PROVIDER_TEXT));

    const result = await runAnalysis(null, form());

    expect(result.error).toBe(
      "AI analysis failed. Check that the active AI engine is reachable, then try again — the error's type has been logged.",
    );
    expect(everythingLogged()).not.toContain("vnet-hub");
  });
});

describe("runAllAnalysis when the AI calls fail", () => {
  it("says the stored key can no longer be decrypted, in place of a general 'they all failed'", async () => {
    mocks.analyzeEngagement.mockRejectedValue(new ByoKeyUndecryptableError(undecryptableKeyMessage("openai")));

    const result = await runAllAnalysis(null, form());

    expect(result.error).toBe(undecryptableKeyMessage("openai"));
    expect(mocks.createMany).not.toHaveBeenCalled();
  });

  it("keeps its own generic sentence when the runs failed for another reason, and logs them by type only", async () => {
    mocks.analyzeEngagement.mockRejectedValue(new AuthenticationError(PROVIDER_TEXT));

    const result = await runAllAnalysis(null, form());

    expect(result.error).toMatch(/^All 11 analysis types failed/);
    expect(result.error).not.toContain("sk-test");
    expect(result.error).not.toContain("vnet-hub");
    expect(logged).toHaveBeenCalledWith("[runAllAnalysis][error]", { errorClass: "AuthenticationError", status: 401 });
    expect(everythingLogged()).not.toContain("sk-test");
  });
});
