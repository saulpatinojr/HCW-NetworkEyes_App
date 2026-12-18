import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Independent review 2026-12-18 (M-b, M-c). The report builder used to turn every failed section
// into a "pending review" placeholder, so a stored key that could no longer be decrypted produced
// a whole report of placeholders and no reason. It also printed the provider's whole error.

const mocks = vi.hoisted(() => ({ generateAiCompletion: vi.fn() }));

vi.mock("@/lib/prisma", () => ({ prisma: {} }));
vi.mock("@/lib/ai-engine", () => ({ generateAiCompletion: mocks.generateAiCompletion }));
vi.mock("@/lib/openai", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/openai")>()),
  fetchMsLearnContext: async () => "",
}));

import { ByoKeyUndecryptableError, undecryptableKeyMessage } from "@/lib/ai-byo-credentials";
import type { DeliverableContext } from "@/lib/openai";

import { generateComprehensiveReport } from "./report-orchestrator";

const PROVIDER_TEXT = "overloaded; prompt mentioned vnet-hub 10.0.0.0/16";

class APIStatusError extends Error {
  status = 529;
}

const CONTEXT = {
  type: "COMPREHENSIVE_ASSESSMENT",
  title: "Example assessment",
  clientOrg: "Example Org",
  engagementName: "Example engagement",
  findings: [
    {
      id: "f-1",
      title: "Subnet without NSG",
      severity: "HIGH",
      category: "Segmentation",
      description: "Subnet snet-example has no network security group.",
      recommendation: "Attach one.",
      aiGenerated: false,
    },
  ],
  topologyJson: null,
  documents: [],
  credentialsInfo: [],
} as unknown as DeliverableContext;

let logged: ReturnType<typeof vi.spyOn>;

beforeEach(() => {
  mocks.generateAiCompletion.mockReset();
  logged = vi.spyOn(console, "error").mockImplementation(() => {});
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe("generateComprehensiveReport", () => {
  it("stops with the fixed sentence when the stored key can no longer be decrypted, without retrying", async () => {
    mocks.generateAiCompletion.mockRejectedValue(new ByoKeyUndecryptableError(undecryptableKeyMessage("anthropic")));
    const progress: string[] = [];

    const outcome = await generateComprehensiveReport(CONTEXT, (update) => {
      progress.push(`${update.stepId}:${update.status}`);
    }).catch((error: unknown) => error);

    expect(outcome).toBeInstanceOf(ByoKeyUndecryptableError);
    expect((outcome as Error).message).toBe(undecryptableKeyMessage("anthropic"));
    // The first batch only (at most two sections), one attempt each: no second attempt and no
    // later batch. Without the stop, every section with data would be tried twice.
    expect(mocks.generateAiCompletion.mock.calls.length).toBeGreaterThanOrEqual(1);
    expect(mocks.generateAiCompletion.mock.calls.length).toBeLessThanOrEqual(2);
    expect(progress.some((line) => line.endsWith(":failed"))).toBe(false);
  });

  it("still turns any other failure into a placeholder, and logs its class and status only", async () => {
    vi.useFakeTimers();
    mocks.generateAiCompletion.mockRejectedValue(new APIStatusError(PROVIDER_TEXT));

    const pending = generateComprehensiveReport(CONTEXT);
    await vi.runAllTimersAsync();
    const report = await pending;

    expect(report).toContain("This section is pending review");
    expect(report).toContain("[REVIEW REQUIRED] Automated synthesis of the executive summary failed");
    expect(report).not.toContain("vnet-hub");
    expect(logged).toHaveBeenCalledWith("[report-orchestrator] executive summary failed", {
      errorClass: "APIStatusError",
      status: 529,
    });
    for (const call of logged.mock.calls) {
      expect(call).toHaveLength(2);
      expect(call[0]).toMatch(/^\[report-orchestrator\] (section [a-z]+ failed twice|executive summary failed)$/);
      expect(call[1]).toEqual({ errorClass: "APIStatusError", status: 529 });
    }
    expect(JSON.stringify(logged.mock.calls)).not.toContain("vnet-hub");
  });
});
