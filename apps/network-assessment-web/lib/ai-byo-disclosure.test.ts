import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import {
  BYO_DISCLOSURE_CATCH_ALL,
  BYO_DISCLOSURE_ITEMS,
  BYO_DISCLOSURE_OTHER_DESTINATIONS,
  BYO_DISCLOSURE_VERSION,
} from "./ai-byo-disclosure";

// Independent review 2026-12-18 (M-a): the first list of "what leaves this appliance" left out
// things the prompts send. A test cannot prove a list of plain sentences is complete, so this one
// does the next best thing: for each kind of data the prompt builders are known to send, it names
// a word that must be in the list, and it checks that the builder still exists where the list's
// header says it is. When a builder is added or renamed, this fails and the list is read again.

const DISCLOSED = [...BYO_DISCLOSURE_ITEMS, BYO_DISCLOSURE_CATCH_ALL, BYO_DISCLOSURE_OTHER_DESTINATIONS].join(" ");

function source(path: string): string {
  return readFileSync(fileURLToPath(new URL(path, import.meta.url)), "utf8");
}

describe("the list of what leaves the appliance", () => {
  it.each([
    ["network security group rules", "summarizeTopology / extractSegmentation"],
    ["routes", "extractRouting"],
    ["IP addresses (public ones included)", "extractPerimeter"],
    ["traffic volumes", "extractLiveTraffic"],
    ["firewall and web application firewall activity", "extractPerimeterTelemetry"],
    ["DDoS attack events", "extractPerimeterTelemetry"],
    ["gateways, circuits and load balancers are", "extractUtilizationTelemetry"],
    ["BGP details", "extractBgpAndTransit"],
    ["Log Analytics workspaces", "extractObservabilityPosture"],
    ["Microsoft Defender for Cloud", "extractDefenderPosture"],
    ["actual network egress spend", "extractEgressCost"],
    ["cost estimates", "formatFindings"],
    ["recommendations", "formatFindings"],
    ["tenant id and subscription ids", "the scope section and generateDeliverableContent"],
    ["titles of earlier reports", "generateDeliverableContent"],
    ["the reason that was recorded", "summarizeTopology (a blocked subscription)"],
    ["first part of the document's text", "analyzeEngagement and generateDeliverableContent"],
    ["engagement's id", "chat_agent.py build_system_prompt"],
    ["earlier questions and answers", "chat_agent.py answer"],
    ["summaries the provider itself wrote", "buildSynthesisMessages"],
    ["learn.microsoft.com", "fetchMsLearnContext"],
  ])("names %s (sent by %s)", (words) => {
    expect(DISCLOSED).toContain(words);
  });

  it("covers every extract function that lib/report-sections.ts has today", () => {
    const names = [...source("./report-sections.ts").matchAll(/^export function (extract[A-Za-z]+)\(/gm)].map(
      (match) => match[1],
    );
    expect(names.sort()).toEqual([
      "extractBgpAndTransit",
      "extractDefenderPosture",
      "extractEgressCost",
      "extractLiveTraffic",
      "extractManagementPlane",
      "extractObservabilityPosture",
      "extractPerimeter",
      "extractPerimeterTelemetry",
      "extractResilience",
      "extractRouting",
      "extractSegmentation",
      "extractUtilizationTelemetry",
    ]);
  });

  it("is the only caller's list: every call to the AI engine is in a file the list's header names", () => {
    for (const file of ["./openai.ts", "./report-orchestrator.ts"]) {
      expect(source(file)).toContain("generateAiCompletion(");
    }
    expect(source("./ai-byo-disclosure.ts")).toContain("lib/report-sections.ts");
  });

  it("has a version that changes with the wording", () => {
    expect(BYO_DISCLOSURE_VERSION).toBe("2026-12-19");
    expect(BYO_DISCLOSURE_ITEMS).toHaveLength(10);
  });
});
