/**
 * Logging an error without logging what it says.
 *
 * An error from an AI provider's library carries the provider's own text. That text can repeat
 * parts of the prompt (network details, a document, a user's question), and an "invalid key"
 * answer can include a partly masked copy of the key. A whole error object passed to
 * console.error prints all of it, with the request it belonged to. So the code paths that call
 * an AI engine log this record instead: a fixed label, the error's class and, when the error
 * carries one, the HTTP status. Never the message, never the object.
 *
 * The Python side has the same rule: network_assessment/api_errors.py redact_exception().
 */

export type SafeErrorRecord = {
  /** The error's class, for example "AuthenticationError" or "APIConnectionTimeoutError". */
  errorClass: string;
  /** The HTTP status the error carries, when it carries a real one. */
  status?: number;
};

const CLASS_NAME = /^[A-Za-z_$][A-Za-z0-9_$]{0,79}$/;

function classNameOf(error: unknown): string {
  if (error === null) return "null";
  if (typeof error !== "object") return typeof error; // "string", "undefined", …: the kind, never the value
  const name = (error as { constructor?: { name?: unknown } }).constructor?.name;
  // A class name is an identifier. Anything else (a name someone set to a sentence) is not printed.
  return typeof name === "string" && CLASS_NAME.test(name) ? name : "Error";
}

export function safeErrorRecord(error: unknown): SafeErrorRecord {
  const record: SafeErrorRecord = { errorClass: classNameOf(error) };
  const status = error && typeof error === "object" ? (error as { status?: unknown }).status : undefined;
  if (typeof status === "number" && Number.isInteger(status) && status >= 100 && status <= 599) {
    record.status = status;
  }
  return record;
}

/** console.error with a fixed label and the safe record only. `label` must be a fixed string, never data. */
export function logErrorSafely(label: string, error: unknown): void {
  console.error(label, safeErrorRecord(error));
}
