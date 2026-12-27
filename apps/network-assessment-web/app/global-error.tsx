"use client";

// Last-resort boundary: catches errors thrown by the root layout itself.
// Must render its own <html>/<body> because it replaces the root layout.
export default function GlobalError({
  error,
}: {
  error: Error & { digest?: string };
}) {
  return (
    <html lang="en">
      {/* Deliberate single dark brand look — globals.css does not load here, so
          colors are the app palette inlined (theme.css, dark). */}
      <body style={{ fontFamily: "system-ui, sans-serif", display: "grid", placeItems: "center", minHeight: "100vh", margin: 0, background: "#121315", color: "#f4f6f9" }}>
        <div style={{ textAlign: "center", maxWidth: 420, padding: 24 }}>
          <h1 style={{ fontSize: 24, fontWeight: 600 }}>This page couldn&apos;t load</h1>
          <p style={{ fontSize: 14, color: "#bbbdc4" }}>
            A server error occurred and has been logged.
            {error.digest ? ` Error reference: ${error.digest}` : ""}
          </p>
          {/* A link to this same address, not a button: this page can be served without a CSP nonce, so no script runs. */}
          <a
            href=""
            style={{ display: "inline-block", textDecoration: "none", marginTop: 16, padding: "12px 24px", borderRadius: 24, border: 0, background: "#96d4d8", color: "#002d30", fontWeight: 600, cursor: "pointer" }}
          >
            Reload
          </a>
        </div>
      </body>
    </html>
  );
}
