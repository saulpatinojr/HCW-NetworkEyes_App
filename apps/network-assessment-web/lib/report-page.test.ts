import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

// The report page is served by app/api/deliverables/[id]/route.ts as a document of its own, outside the app's layout, so
// it cannot load app/theme.css and repeats NetworkEyes' colors. These tests keep the two in step.
const root = path.resolve(__dirname, "..");
const route = readFileSync(path.join(root, "app/api/deliverables/[id]/route.ts"), "utf8");
const theme = readFileSync(path.join(root, "app/theme.css"), "utf8");

function colors(css: string): Map<string, string> {
  return new Map([...css.matchAll(/--([\w-]+):\s*(light-dark\([^)]*\))/g)].map((m) => [m[1], m[2]]));
}

describe("the report page", () => {
  it("has the colors of the design file", () => {
    const shared = theme.slice(theme.indexOf(":root {"), theme.indexOf(":root.light"));
    const own = theme.slice(theme.indexOf("[data-app='networkeyes']"), theme.indexOf("[data-app='migrateorchestrator']"));
    const wanted = new Map([...colors(shared), ...colors(own)]);
    const used = colors(route);
    expect(used.size).toBeGreaterThan(10);
    for (const [name, value] of used) expect(value, name).toBe(wanted.get(name));
  });

  it("names only a font and a logo that the web app serves", () => {
    for (const file of ["/figtree.woff2", "/logo.svg"]) {
      expect(route).toContain(`"${file}"`);
      expect(existsSync(path.join(root, "public", file))).toBe(true);
    }
  });
});
