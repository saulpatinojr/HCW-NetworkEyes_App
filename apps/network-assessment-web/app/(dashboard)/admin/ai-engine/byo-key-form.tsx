"use client";

import { useActionState } from "react";

import {
  clearByoApiKeyAction,
  setByoApiKeyAction,
  type ByoKeyActionState,
} from "@/app/(dashboard)/admin/ai-engine/actions";
import { BYO_DISCLOSURE_ACKNOWLEDGEMENT, BYO_DISCLOSURE_FIELD } from "@/lib/ai-byo-disclosure";

// This page is shown to administrators only, and every action checks the role again on the server.

const buttonClass =
  "rounded-lg px-4 py-2 text-sm font-semibold transition disabled:cursor-not-allowed disabled:bg-navy-200 disabled:text-navy-500 dark:disabled:bg-navy-700 dark:disabled:text-navy-400";

function Feedback({ state }: { state: ByoKeyActionState }) {
  if (!state) return null;
  if (state.error) {
    return (
      <p role="alert" className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800 dark:border-amber-800 dark:bg-amber-900/30 dark:text-amber-300">
        {state.error}
      </p>
    );
  }
  if (state.success) {
    return (
      <p role="status" className="mt-3 rounded-xl border border-teal-200 bg-teal-50 p-3 text-sm text-teal-800 dark:border-teal-800 dark:bg-teal-900/30 dark:text-teal-300">
        {state.success}
      </p>
    );
  }
  return null;
}

/** The "remove this key" button on its own; also used for a key left over in saas mode. */
export function RemoveKeyForm({ provider }: { provider: "anthropic" | "openai" }) {
  const [clearState, clearAction, clearing] = useActionState(clearByoApiKeyAction, null);

  return (
    <div>
      <form action={clearAction}>
        <input type="hidden" name="provider" value={provider} />
        <button
          type="submit"
          disabled={clearing}
          className={`${buttonClass} border border-navy-200 bg-white text-navy-700 hover:bg-navy-50 dark:border-navy-700 dark:bg-navy-900 dark:text-navy-100`}
        >
          {clearing ? "Removing…" : "Clear key"}
        </button>
      </form>
      <Feedback state={clearState} />
    </div>
  );
}

export function ByoKeyForm({
  provider,
  label,
  configured,
}: {
  provider: "anthropic" | "openai";
  label: string;
  configured: boolean;
}) {
  const [saveState, saveAction, saving] = useActionState(setByoApiKeyAction, null);
  const acknowledgeId = `acknowledge-${provider}`;

  return (
    <div className="mt-6 space-y-3">
      <form action={saveAction} className="space-y-3">
        <input type="hidden" name="provider" value={provider} />
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            type="password"
            name="apiKey"
            aria-label={`${label} API key`}
            autoComplete="off"
            spellCheck={false}
            placeholder={configured ? `Replace ${label} key` : `Paste ${label} API key`}
            disabled={saving}
            className="flex-1 rounded-lg border border-navy-200 bg-white px-3 py-2 font-mono text-sm text-navy-900 placeholder:text-navy-400 disabled:bg-navy-50 dark:border-navy-700 dark:bg-navy-950 dark:text-white"
          />
          <button
            type="submit"
            disabled={saving}
            className={`${buttonClass} bg-primary text-on-primary hover:bg-primary/90`}
          >
            {saving ? "Verifying…" : configured ? "Replace key" : "Save key"}
          </button>
        </div>
        <div className="flex items-start gap-2 text-sm text-navy-700 dark:text-navy-100">
          <input
            id={acknowledgeId}
            type="checkbox"
            name={BYO_DISCLOSURE_FIELD}
            required
            disabled={saving}
            className="mt-1 h-4 w-4 rounded border-navy-300"
          />
          <label htmlFor={acknowledgeId}>{BYO_DISCLOSURE_ACKNOWLEDGEMENT}</label>
        </div>
      </form>
      <Feedback state={saveState} />

      {configured && <RemoveKeyForm provider={provider} />}
    </div>
  );
}
