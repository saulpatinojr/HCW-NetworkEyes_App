import { createCipheriv, createDecipheriv, randomBytes } from "crypto";

// AES-256-GCM for the secrets the web tier stores in the database (cloud credentials and the
// bring-your-own AI keys). The Python twin is network_assessment/core/credential_crypto.py: the
// two must accept and refuse exactly the same keys and the same stored values, and
// tests/unit/test_credential_crypto.py and crypto.test.ts hold one shared test vector.

const ALGO = "aes-256-gcm" as const;
const KEY_ENV = "CREDENTIAL_ENCRYPTION_KEY";
const KEY_BYTES = 32;
const IV_BYTES = 12; // 96-bit nonce, the GCM standard
const TAG_BYTES = 16; // full 128-bit integrity tag; a shorter one is refused
const STRICT_BASE64 = /^[A-Za-z0-9+/]*={0,2}$/;

/** A key that is missing or malformed, or a stored value that cannot be decrypted. The message never holds key material. */
export class CredentialCryptoError extends Error {}

/**
 * The fixed sentence for "this stored value does not decrypt". It happens when the value was
 * encrypted under a different CREDENTIAL_ENCRYPTION_KEY (the key was changed) or was altered.
 */
export const DECRYPT_FAILED_MESSAGE =
  "A stored secret could not be decrypted. Either CREDENTIAL_ENCRYPTION_KEY was changed after the secret was saved, " +
  "or the stored value was altered. Enter the secret again.";

/** Strict base64, as Python's b64decode(validate=True): only the base64 alphabet, correct padding, nothing after it. */
function decodeStrictBase64(value: string): Buffer | null {
  if (value.length % 4 !== 0 || !STRICT_BASE64.test(value)) return null;
  return Buffer.from(value, "base64");
}

function getKey(): Buffer {
  const b64 = (process.env[KEY_ENV] ?? "").trim();
  if (!b64) throw new CredentialCryptoError(`${KEY_ENV} is not set`);
  const key = decodeStrictBase64(b64);
  if (!key) throw new CredentialCryptoError(`${KEY_ENV} is not valid base64`);
  if (key.length !== KEY_BYTES)
    throw new CredentialCryptoError(`${KEY_ENV} must decode to exactly ${KEY_BYTES} bytes`);
  return key;
}

/** Throws CredentialCryptoError unless the encryption key is set and well formed. Call it before doing work that ends in encrypt(). */
export function assertEncryptionKeyUsable(): void {
  getKey();
}

/**
 * Encrypt a plaintext string with AES-256-GCM.
 * Returns "ivB64:tagB64:ciphertextB64" — all base64, colon-delimited.
 */
export function encrypt(plaintext: string): string {
  const key = getKey();
  const iv = randomBytes(IV_BYTES);
  const cipher = createCipheriv(ALGO, key, iv, { authTagLength: TAG_BYTES });
  const encrypted = Buffer.concat([
    cipher.update(plaintext, "utf8"),
    cipher.final(),
  ]);
  const tag = cipher.getAuthTag();
  return [iv.toString("base64"), tag.toString("base64"), encrypted.toString("base64")].join(":");
}

/**
 * Decrypt a value produced by encrypt().
 * Throws CredentialCryptoError: "Invalid ciphertext format" for a value of the wrong shape (a
 * nonce that is not 12 bytes or an integrity tag that is not 16 bytes included), and
 * DECRYPT_FAILED_MESSAGE when the key is wrong or the value was tampered with.
 */
export function decrypt(ciphertext: string): string {
  const key = getKey();
  const parts = ciphertext.split(":");
  if (parts.length !== 3) throw new CredentialCryptoError("Invalid ciphertext format");
  const [iv, tag, data] = parts.map(decodeStrictBase64);
  if (!iv || !tag || !data || iv.length !== IV_BYTES || tag.length !== TAG_BYTES) {
    throw new CredentialCryptoError("Invalid ciphertext format");
  }
  const decipher = createDecipheriv(ALGO, key, iv, { authTagLength: TAG_BYTES });
  decipher.setAuthTag(tag);
  try {
    return Buffer.concat([decipher.update(data), decipher.final()]).toString("utf8");
  } catch {
    // Node's own error here ("Unsupported state or unable to authenticate data") says nothing an
    // administrator can act on. The cause is dropped on purpose: nothing from the cipher is passed on.
    throw new CredentialCryptoError(DECRYPT_FAILED_MESSAGE);
  }
}
