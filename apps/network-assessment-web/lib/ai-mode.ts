import { type AiMode, normalizeAiMode } from "./ai-engine-rules";

/**
 * The deployment's AI mode, read from NETWORK_ASSESSMENT_AI_MODE (set by the deployment; the
 * server copies the older setting name to this one when it starts, see lib/legacy-env.ts).
 * It is "byo-api" only when the value is exactly that; unset, blank or anything else is "saas".
 *
 * It lives in its own small file so that both lib/ai-engine.ts and lib/ai-byo-credentials.ts
 * can ask the same question without importing each other.
 */
export function getAiMode(): AiMode {
  return normalizeAiMode(process.env.NETWORK_ASSESSMENT_AI_MODE);
}
