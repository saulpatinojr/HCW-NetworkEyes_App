import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { staticPages } from "../scripts/check-prerendered-pages.mjs";

const read = (file: string) => readFileSync(path.join(__dirname, "..", file), "utf8");

describe("pages and the CSP nonce", () => {
  it("reports a page that was prerendered, and only pages", () => {
    const routes = { "/local-admin": {}, "/_global-error": {}, "/favicon.ico": {} };
    const dynamicRoutes = { "/engagements/[id]": {} };
    expect(staticPages({ version: 4, routes, dynamicRoutes })).toEqual(["/engagements/[id]", "/local-admin"]);
    expect(staticPages({ version: 4, routes: { "/_global-error": {} }, dynamicRoutes: {} })).toEqual([]);
  });

  it("refuses a manifest it does not understand", () => {
    expect(() => staticPages({ version: 5, routes: { "/_global-error": {} }, dynamicRoutes: {} })).toThrow(/new shape/);
    expect(() => staticPages({ version: 4, routes: {}, dynamicRoutes: {} })).toThrow(/new shape/);
  });

  it("keeps the one static error page usable without scripts", () => {
    expect(read("app/global-error.tsx")).not.toContain("onClick");
  });

  it("runs the check in the image build", () => {
    expect(read("Dockerfile")).toContain("node scripts/check-prerendered-pages.mjs .next/prerender-manifest.json");
  });

  it("never lets the browser put the local admin password in the address", () => {
    expect(read("app/local-admin/page.tsx")).toMatch(/<form method="post" onSubmit=/);
  });
});
