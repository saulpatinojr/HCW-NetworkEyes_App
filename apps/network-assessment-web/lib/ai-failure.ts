import { byoKeyProblemMessage } from "@/lib/ai-byo-credentials";
import { logErrorSafely } from "@/lib/safe-error-log";

/**
 * What every server action does when a call to the AI engine fails: log it safely, and choose
 * the sentence the user is shown.
 *
 * - The log gets a fixed label, the error's class and its HTTP status (lib/safe-error-log.ts),
 *   never the provider's text.
 * - When the stored bring-your-own key can no longer be decrypted (the appliance's encryption key
 *   was changed), the user is shown that fixed sentence, so an administrator knows to paste the
 *   key again. It is the only error whose own text is shown.
 * - Otherwise the user gets one of the caller's two fixed sentences. The error's text is read
 *   here only to choose between them, as before; it is never shown and never logged.
 */
export function describeAiFailure(
  label: string,
  error: unknown,
  sentences: { accessDenied: string; other: string },
): string {
  logErrorSafely(label, error);
  const keyProblem = byoKeyProblemMessage(error);
  if (keyProblem) return keyProblem;
  const text = error instanceof Error ? error.message : String(error);
  if (text.includes("401") || text.includes("PermissionDenied") || text.includes("lacks the required")) {
    return sentences.accessDenied;
  }
  return sentences.other;
}
