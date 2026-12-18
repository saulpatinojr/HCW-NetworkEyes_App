import { afterEach, describe, expect, it, vi } from "vitest";

import { logErrorSafely, safeErrorRecord } from "./safe-error-log";

// Independent review 2026-12-18 (M-c): the web tier printed whole error objects from the AI
// libraries. A provider's error text can repeat the prompt, and a "bad key" answer can carry a
// partly masked copy of the key. These tests hold that the log record has neither.

const PROVIDER_TEXT = "invalid x-api-key sk-test-...ABCD for a prompt about vnet-hub 10.0.0.0/16";

class AuthenticationError extends Error {
  status = 401;
  headers = { "x-request-id": "req_123" };
  error = { message: PROVIDER_TEXT };
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("safeErrorRecord", () => {
  it("keeps the error's class and HTTP status, and nothing else", () => {
    const record = safeErrorRecord(new AuthenticationError(PROVIDER_TEXT));

    expect(record).toEqual({ errorClass: "AuthenticationError", status: 401 });
    expect(JSON.stringify(record)).not.toContain("sk-test");
    expect(JSON.stringify(record)).not.toContain("vnet-hub");
  });

  it("leaves out a status that is not a real HTTP status", () => {
    for (const status of ["401", 0, 99, 600, 401.5, Number.NaN, null, { toString: () => PROVIDER_TEXT }]) {
      const record = safeErrorRecord(Object.assign(new Error("x"), { status }));
      expect(record).toEqual({ errorClass: "Error" });
    }
  });

  it("never prints a thrown value that is not an error object", () => {
    expect(safeErrorRecord(PROVIDER_TEXT)).toEqual({ errorClass: "string" });
    expect(safeErrorRecord(undefined)).toEqual({ errorClass: "undefined" });
    expect(safeErrorRecord(null)).toEqual({ errorClass: "null" });
    expect(safeErrorRecord({ message: PROVIDER_TEXT, status: 503 })).toEqual({ errorClass: "Object", status: 503 });
  });

  it("does not trust a class name that is not an identifier", () => {
    const Odd = { [PROVIDER_TEXT]: class extends Error {} }[PROVIDER_TEXT];
    expect(safeErrorRecord(new Odd("x"))).toEqual({ errorClass: "Error" });
  });
});

describe("logErrorSafely", () => {
  it("writes the fixed label and the safe record only", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});

    logErrorSafely("[runAnalysis][error]", new AuthenticationError(PROVIDER_TEXT));

    expect(spy).toHaveBeenCalledExactlyOnceWith("[runAnalysis][error]", {
      errorClass: "AuthenticationError",
      status: 401,
    });
  });
});
