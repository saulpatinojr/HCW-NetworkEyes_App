// Fails the image build when Next.js prerendered a page to static HTML.
//
// middleware.ts sends a Content-Security-Policy whose script-src holds a new nonce for each request. Next.js puts that
// nonce on its scripts only while it renders the page, so static HTML carries none and the browser refuses its inline
// scripts, which stops the page from working. That shipped once: /auth/signin and /local-admin were static, so nobody could use the local administrator.
//
// Usage: node scripts/check-prerendered-pages.mjs .next/prerender-manifest.json
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

// The error document Next.js always writes at build time; app/global-error.tsx works without scripts for that reason.
const ERROR_DOCUMENT = "/_global-error";
const ALLOWED = new Set([ERROR_DOCUMENT, "/favicon.ico"]);
const MANIFEST_VERSION = 4;

/** Routes in a prerender manifest that are pages the nonce cannot reach. */
export function staticPages(manifest) {
  // A manifest this script cannot read must stop the build, not pass as "nothing found".
  if (manifest.version !== MANIFEST_VERSION || !(ERROR_DOCUMENT in manifest.routes)) {
    throw new Error("prerender-manifest.json has a new shape: check this script against the installed Next.js.");
  }
  const routes = [...Object.keys(manifest.routes), ...Object.keys(manifest.dynamicRoutes)];
  return routes.filter((route) => !ALLOWED.has(route)).sort();
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const found = staticPages(JSON.parse(readFileSync(process.argv[2], "utf8")));
  if (found.length > 0) {
    console.error(`Prerendered pages cannot receive the CSP nonce, so their inline scripts would be blocked: ${found.join(", ")}`);
    process.exit(1);
  }
  console.log("No prerendered pages: every page can receive the CSP nonce.");
}
