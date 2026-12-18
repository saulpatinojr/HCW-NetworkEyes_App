import { randomBytes } from "crypto";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";

import {
  assertEncryptionKeyUsable,
  CredentialCryptoError,
  DECRYPT_FAILED_MESSAGE,
  decrypt,
  encrypt,
} from "./crypto";

describe("crypto (AES-256-GCM)", () => {
  const original = process.env.CREDENTIAL_ENCRYPTION_KEY;

  beforeAll(() => {
    // 32-byte key, base64 — a throwaway test key, never a real secret.
    process.env.CREDENTIAL_ENCRYPTION_KEY = randomBytes(32).toString("base64");
  });
  afterAll(() => {
    if (original === undefined) delete process.env.CREDENTIAL_ENCRYPTION_KEY;
    else process.env.CREDENTIAL_ENCRYPTION_KEY = original;
  });

  it("round-trips plaintext", () => {
    const plaintext = "sp-client-value-«ünïçøde»-123";
    const ct = encrypt(plaintext);
    expect(ct).not.toContain(plaintext);
    expect(decrypt(ct)).toBe(plaintext);
  });

  it("produces a unique IV per call (ciphertext differs for same input)", () => {
    const a = encrypt("same");
    const b = encrypt("same");
    expect(a).not.toBe(b);
    expect(decrypt(a)).toBe("same");
    expect(decrypt(b)).toBe("same");
  });

  it("uses the iv:tag:ciphertext base64 format", () => {
    const parts = encrypt("x").split(":");
    expect(parts).toHaveLength(3);
    parts.forEach((p) => expect(p).toMatch(/^[A-Za-z0-9+/]+=*$/));
  });

  it("rejects a tampered ciphertext (GCM auth tag mismatch)", () => {
    const ct = encrypt("tamper-me");
    const [iv, tag, data] = ct.split(":");
    // Flip a byte in the ciphertext segment.
    const buf = Buffer.from(data, "base64");
    buf[0] = buf[0] ^ 0xff;
    const tampered = [iv, tag, buf.toString("base64")].join(":");
    expect(() => decrypt(tampered)).toThrow();
  });

  it("rejects a tampered auth tag", () => {
    const ct = encrypt("tamper-tag");
    const [iv, tag, data] = ct.split(":");
    const buf = Buffer.from(tag, "base64");
    buf[0] = buf[0] ^ 0xff;
    expect(() => decrypt([iv, buf.toString("base64"), data].join(":"))).toThrow();
  });

  it("rejects a malformed ciphertext string", () => {
    expect(() => decrypt("not-a-valid-format")).toThrow("Invalid ciphertext format");
  });

  // Security review 2026-12-18, finding M4: Node accepts an integrity tag of 4, 8 or 12 bytes
  // unless the tag length is fixed. A 4-byte tag can be guessed in about four billion tries.
  it.each([12, 8, 4])("rejects an integrity tag cut down to %i bytes", (bytes) => {
    const [iv, tag, data] = encrypt("truncate-my-tag").split(":");
    const shortTag = Buffer.from(tag, "base64").subarray(0, bytes).toString("base64");
    expect(() => decrypt([iv, shortTag, data].join(":"))).toThrow("Invalid ciphertext format");
  });

  it.each([8, 16])("rejects a nonce of %i bytes (it must be 12)", (bytes) => {
    const [, tag, data] = encrypt("wrong-nonce").split(":");
    const iv = randomBytes(bytes).toString("base64");
    expect(() => decrypt([iv, tag, data].join(":"))).toThrow("Invalid ciphertext format");
  });

  it("rejects a part that is not strict base64, as the Python side does", () => {
    const [iv, tag, data] = encrypt("strict").split(":");
    expect(() => decrypt([iv, tag, `${data}!!`].join(":"))).toThrow("Invalid ciphertext format");
    expect(() => decrypt([`${iv} `, tag, data].join(":"))).toThrow("Invalid ciphertext format");
  });

  it("round-trips an empty string", () => {
    expect(decrypt(encrypt(""))).toBe("");
  });

  it("throws CredentialCryptoError for every refusal", () => {
    expect(() => decrypt("not-a-valid-format")).toThrow(CredentialCryptoError);
  });
});

// The same vector as tests/unit/test_credential_crypto.py (NODE_BLOB). If either side changes the
// stored format, one of the two tests fails. A fixed, obviously fake key: 32 bytes of 0x0b.
const FIXTURE_KEY_B64 = "CwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCws="; // pragma: allowlist secret
const SHARED_BLOB = "AAECAwQFBgcICQoL:p06uXPcouNmno+nMmO/COA==:iAHivVSyFlbamd1nGXMW8wfNuGkcoEhsq5j/Q2XQ"; // pragma: allowlist secret
const SHARED_PLAINTEXT = "sk-test-fixture-not-a-real-key"; // pragma: allowlist secret

describe("crypto key handling and the shared vector", () => {
  const original = process.env.CREDENTIAL_ENCRYPTION_KEY;

  beforeEach(() => {
    process.env.CREDENTIAL_ENCRYPTION_KEY = FIXTURE_KEY_B64;
  });
  afterEach(() => {
    if (original === undefined) delete process.env.CREDENTIAL_ENCRYPTION_KEY;
    else process.env.CREDENTIAL_ENCRYPTION_KEY = original;
  });

  it("decrypts the vector shared with the Python twin (the stored format has not changed)", () => {
    expect(decrypt(SHARED_BLOB)).toBe(SHARED_PLAINTEXT);
  });

  it("accepts the key with surrounding white space, as the Python side does", () => {
    process.env.CREDENTIAL_ENCRYPTION_KEY = `  ${FIXTURE_KEY_B64}\n`;
    expect(decrypt(SHARED_BLOB)).toBe(SHARED_PLAINTEXT);
  });

  // Finding L8: Node's base64 decoder stops quietly at the first character it does not know,
  // so a key with junk after it used to be accepted here and refused by the API tier.
  it.each([
    ["junk after valid base64", `${FIXTURE_KEY_B64}!!junk`],
    ["a space inside", `${FIXTURE_KEY_B64.slice(0, 10)} ${FIXTURE_KEY_B64.slice(10)}`],
    ["the url-safe alphabet", FIXTURE_KEY_B64.replace("C", "-")],
    ["missing padding", FIXTURE_KEY_B64.slice(0, -1)],
  ])("refuses a key with %s", (_name, key) => {
    process.env.CREDENTIAL_ENCRYPTION_KEY = key;
    expect(() => assertEncryptionKeyUsable()).toThrow("CREDENTIAL_ENCRYPTION_KEY is not valid base64");
    expect(() => encrypt("x")).toThrow(CredentialCryptoError);
  });

  it("refuses a key that is not exactly 32 bytes", () => {
    process.env.CREDENTIAL_ENCRYPTION_KEY = Buffer.alloc(31, 0x0b).toString("base64");
    expect(() => assertEncryptionKeyUsable()).toThrow("must decode to exactly 32 bytes");
    process.env.CREDENTIAL_ENCRYPTION_KEY = Buffer.alloc(33, 0x0b).toString("base64");
    expect(() => assertEncryptionKeyUsable()).toThrow("must decode to exactly 32 bytes");
  });

  it("refuses a missing or blank key", () => {
    delete process.env.CREDENTIAL_ENCRYPTION_KEY;
    expect(() => assertEncryptionKeyUsable()).toThrow("CREDENTIAL_ENCRYPTION_KEY is not set");
    process.env.CREDENTIAL_ENCRYPTION_KEY = "   ";
    expect(() => assertEncryptionKeyUsable()).toThrow("CREDENTIAL_ENCRYPTION_KEY is not set");
  });

  it("never puts the key in an error message", () => {
    const bad = `${FIXTURE_KEY_B64}!!junk`;
    process.env.CREDENTIAL_ENCRYPTION_KEY = bad;
    let message = "";
    try {
      assertEncryptionKeyUsable();
    } catch (error) {
      message = (error as Error).message;
    }
    expect(message).not.toBe("");
    expect(message).not.toContain(FIXTURE_KEY_B64);
  });

  // Owner decision 2026-12-18 (4): a changed key fails closed, with one fixed sentence.
  it("fails closed with a fixed sentence when the key was changed after the value was stored", () => {
    process.env.CREDENTIAL_ENCRYPTION_KEY = Buffer.alloc(32, 0x0c).toString("base64");
    let caught: unknown;
    try {
      decrypt(SHARED_BLOB);
    } catch (error) {
      caught = error;
    }
    expect(caught).toBeInstanceOf(CredentialCryptoError);
    const error = caught as Error;
    expect(error.message).toBe(DECRYPT_FAILED_MESSAGE);
    expect(error.message).not.toContain(SHARED_PLAINTEXT);
    expect(error.cause).toBeUndefined();
  });
});
