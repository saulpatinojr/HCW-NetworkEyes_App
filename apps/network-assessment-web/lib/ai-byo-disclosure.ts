/**
 * What the appliance sends to Anthropic or OpenAI in bring-your-own-key mode, in the words the
 * AI Engine page shows an administrator before a key can be saved (owner decision 2026-12-18).
 * The tick that is recorded with each key refers to this wording, by its version.
 *
 * Each line is held to the code that builds the prompts. When one of these starts sending
 * something new, add it here and raise BYO_DISCLOSURE_VERSION:
 *
 *   lib/openai.ts            summarizeTopology, analyzeEngagement, generateDeliverableContent,
 *                            fetchMsLearnContext (the Microsoft Learn look-up)
 *   lib/report-sections.ts   every extract* function, formatFindings, buildEnvironmentSnapshot
 *                            and each section's slice()
 *   lib/report-prompts.ts    buildSectionMessages, buildSynthesisMessages
 *   lib/report-orchestrator.ts
 *   network_assessment/ai_engine/chat_agent.py (build_system_prompt, answer) with
 *   apps/network-assessment-api/routers/chat.py (what it loads for the prompt)
 *
 * Versions. 2026-12-18 was the first wording. 2026-12-19 is a fuller list of the same sending
 * (the code sends nothing new; the first list left items out). A key saved under an older version
 * keeps working and its record keeps the version it was ticked under; the tick is asked again,
 * against the current wording, the next time a key is saved or replaced. Nothing forces a new
 * tick on a key that is already stored.
 */

export const BYO_DISCLOSURE_VERSION = "2026-12-19";

/** Name of the tick box in the key form; the server action reads the same name. */
export const BYO_DISCLOSURE_FIELD = "acknowledgeDisclosure";

export const BYO_DISCLOSURE_INTRO =
  "In this mode the appliance sends assessment data over the internet to the provider whose key is in use " +
  "(Anthropic or OpenAI) every time someone runs an AI analysis or a compliance check, generates a report or asks " +
  "the chat copilot a question. This is what is sent:";

export const BYO_DISCLOSURE_ITEMS: readonly string[] = [
  "The discovered network: the names of subscriptions, resource groups, virtual networks, subnets, network security " +
    "groups, route tables, gateways and their connections, firewalls, load balancers, private endpoints, DNS zones, " +
    "ExpressRoute circuits and the other network resources, with their regions, settings, IP addresses (public ones " +
    "included) and address ranges, DNS servers, routes and network security group rules.",
  "Measurements and live state from the last 24 hours: traffic volumes, how full address spaces, gateways, circuits " +
    "and load balancers are, firewall and web application firewall activity, DDoS attack events with the public IP " +
    "addresses under attack, and BGP details (AS numbers, peer addresses and their state, counts of routes and a " +
    "sample of the learned routes).",
  "Monitoring set-up: how many resources have flow logs, diagnostics and alerts, the names of Log Analytics " +
    "workspaces with how long they keep data, and where Network Watcher is deployed.",
  "Microsoft Defender for Cloud: each unhealthy network assessment, with its severity, its name and the name of the " +
    "resource it is about.",
  "Costs: the actual network egress spend of each subscription for the month so far (from Azure Cost Management), " +
    "and the cost estimates recorded with findings, with their totals.",
  "Findings: their titles, severities, categories, descriptions and recommendations, with the resource types and " +
    "regions recorded with them, any Azure resource names or ids their text contains, and counts of findings by " +
    "severity, category and traffic direction.",
  "Engagement details: the organization name, the engagement name and (in chat) the engagement's id; the report's " +
    "title and the titles of earlier reports; and for reports the label, cloud, tenant id and subscription ids of " +
    "each cloud credential that was scanned.",
  "What could not be read: when a subscription or account could not be scanned, the reason that was recorded, which " +
    "can include the cloud's own error text.",
  "Uploaded documents: each file name and the first part of the document's text (up to 8,000 characters for an " +
    "analysis or compliance check, up to 4,000 for a report).",
  "Chat: every question typed into the copilot, the earlier questions and answers of the same conversation, and the " +
    "pattern the appliance worked out for the network (for example hub and spoke) with its reasons.",
];

/** The catch-all. It is true because every prompt is built only from the engagement's own records. */
export const BYO_DISCLOSURE_CATCH_ALL =
  "In short: anything the discovery collected about the network, anything in a finding, and the first part of any " +
  "uploaded document can be sent. The list above is what the analysis, the reports and the chat use today. A report " +
  "also sends back the short summaries the provider itself wrote for that report's sections.";

/** Not the AI provider, but it also leaves the appliance, so the same section says it. */
export const BYO_DISCLOSURE_OTHER_DESTINATIONS =
  "One more thing leaves the appliance, in every AI mode: when a report is generated, the categories of the " +
  "findings (a few words each, for example \"Segmentation\") are sent to learn.microsoft.com as search words, to " +
  "find Microsoft documentation links. No other assessment data goes there.";

export const BYO_DISCLOSURE_OUTRO =
  "Your agreement with the provider decides how it stores and uses this data. The API key itself is sent only to " +
  "its own provider. Cloud credentials and other stored secrets are never part of what is sent.";

export const BYO_DISCLOSURE_ACKNOWLEDGEMENT =
  "I understand that this data leaves the appliance for the provider, and I am allowed to send it.";

export const BYO_DISCLOSURE_REQUIRED_MESSAGE =
  "Tick the box to confirm you understand what is sent to the provider. No key was saved.";
