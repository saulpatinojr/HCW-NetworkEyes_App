/**
 * What the appliance sends to Anthropic or OpenAI in bring-your-own-key mode, in the words the
 * AI Engine page shows an administrator before a key can be saved (owner decision 2026-12-18).
 *
 * Each line is held to the code that builds the prompts: lib/openai.ts (summarizeTopology,
 * analyzeEngagement, generateDeliverableContent), lib/report-orchestrator.ts with
 * lib/report-prompts.ts and lib/report-sections.ts, and network_assessment/ai_engine/chat_agent.py.
 * When one of those starts sending something new, add it here and raise BYO_DISCLOSURE_VERSION,
 * so the record kept with each key says which wording its administrator agreed to.
 */

export const BYO_DISCLOSURE_VERSION = "2026-12-18";

/** Name of the tick box in the key form; the server action reads the same name. */
export const BYO_DISCLOSURE_FIELD = "acknowledgeDisclosure";

export const BYO_DISCLOSURE_INTRO =
  "In this mode the appliance sends assessment data over the internet to the provider whose key is in use " +
  "(Anthropic or OpenAI) every time someone runs an AI analysis, generates a report or asks the chat copilot a question. " +
  "This is what is sent:";

export const BYO_DISCLOSURE_ITEMS: readonly string[] = [
  "The network topology summary: the names of subscriptions, resource groups, virtual networks, subnets, gateways, " +
    "firewalls and other network resources, with their regions, IP addresses and address ranges, routes and network security group rules.",
  "Findings: their titles, categories, descriptions and recommendations, with the resource types, regions and cost " +
    "estimates recorded with them, and any Azure resource ids their text contains.",
  "Engagement details: the organization name and the engagement name, and for reports the label, tenant id and " +
    "subscription ids of each cloud credential that was scanned.",
  "Uploaded documents: each file name and the first part of the document's text (up to 8,000 characters for an analysis, up to 4,000 for a report).",
  "Chat: every question typed into the copilot, and the earlier questions and answers of the same conversation.",
];

export const BYO_DISCLOSURE_OUTRO =
  "Your agreement with the provider decides how it stores and uses this data. The API key itself is sent only to its own provider.";

export const BYO_DISCLOSURE_ACKNOWLEDGEMENT =
  "I understand that this data leaves the appliance for the provider, and I am allowed to send it.";

export const BYO_DISCLOSURE_REQUIRED_MESSAGE =
  "Tick the box to confirm you understand what is sent to the provider. No key was saved.";
