"use server";

import { revalidatePath } from "next/cache";

import {
  ByoKeyRejectedError,
  clearByoApiKey,
  setByoApiKey,
} from "@/lib/ai-byo-credentials";
import { BYO_DISCLOSURE_FIELD, BYO_DISCLOSURE_REQUIRED_MESSAGE } from "@/lib/ai-byo-disclosure";
import { getAiMode, normalizeAiEngine, setActiveAiEngine } from "@/lib/ai-engine";
import { isByoProvider } from "@/lib/ai-engine-rules";
import { auth } from "@/lib/auth";

export type ByoKeyActionState = { error?: string; success?: string } | null;

/** Shown when a key is sent to a deployment that is not in bring-your-own mode. */
const BYO_MODE_OFF_MESSAGE =
  "Bring-your-own keys are switched off on this deployment: its AI mode (NETWORK_ASSESSMENT_AI_MODE) is not byo-api. No key was saved.";

// Every action here checks the role itself. The page hides its forms from other users, but a
// server action can be called without the page, so the page is never the check.
async function requireAdmin(action: string) {
  const session = await auth();
  if (!session?.user) {
    throw new Error("Authentication required.");
  }
  if (session.user.role !== "ADMIN") {
    throw new Error(`Only admins can ${action}.`);
  }
  return session;
}

export async function setAiEngineAction(formData: FormData): Promise<void> {
  const session = await requireAdmin("switch the active AI engine");

  const engine = normalizeAiEngine(formData.get("engine")?.toString());
  if (!engine) {
    throw new Error("Invalid AI engine.");
  }

  await setActiveAiEngine(engine, session.user.id);
  revalidatePath("/admin/ai-engine");
}

export async function setByoApiKeyAction(
  _prev: ByoKeyActionState,
  formData: FormData,
): Promise<ByoKeyActionState> {
  const session = await requireAdmin("manage AI provider keys");

  // A key is accepted only in bring-your-own mode. An unset or unknown mode is saas (getAiMode).
  if (getAiMode() !== "byo-api") return { error: BYO_MODE_OFF_MESSAGE };

  const provider = formData.get("provider")?.toString() ?? "";
  if (!isByoProvider(provider)) return { error: "Invalid provider." };

  const apiKey = formData.get("apiKey")?.toString().trim() ?? "";
  if (!apiKey) return { error: "Paste an API key first." };

  // The tick box is checked here, on the server; the form's own "required" is a convenience only.
  const disclosureAcknowledged = formData.get(BYO_DISCLOSURE_FIELD)?.toString() === "on";
  if (!disclosureAcknowledged) return { error: BYO_DISCLOSURE_REQUIRED_MESSAGE };

  try {
    await setByoApiKey(provider, apiKey, session.user.id, { disclosureAcknowledged });
  } catch (error) {
    if (error instanceof ByoKeyRejectedError) return { error: error.message };
    throw error;
  }

  revalidatePath("/admin/ai-engine");
  return { success: "Key saved and verified." };
}

// Removing a key is allowed in every AI mode, so a key left over from an earlier byo-api
// deployment can always be taken out. It is still admin-only, and it is recorded.
export async function clearByoApiKeyAction(
  _prev: ByoKeyActionState,
  formData: FormData,
): Promise<ByoKeyActionState> {
  const session = await requireAdmin("manage AI provider keys");

  const provider = formData.get("provider")?.toString() ?? "";
  if (!isByoProvider(provider)) return { error: "Invalid provider." };

  const removed = await clearByoApiKey(provider, session.user.id);
  revalidatePath("/admin/ai-engine");
  return { success: removed ? "Key removed." : "There was no key to remove." };
}
