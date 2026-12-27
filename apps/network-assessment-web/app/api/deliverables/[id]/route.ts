import { auth } from "@/lib/auth";
import { generateSasUrl } from "@/lib/blob";
import { prisma } from "@/lib/prisma";
import { escapeHtml, sanitizeHref } from "@/lib/sanitize-href";
import { marked } from "marked";
import { randomBytes } from "crypto";
import { NextResponse } from "next/server";

// SEC-005: Content-Security-Policy for served deliverable HTML. `default-src
// 'none'` denies everything not explicitly allowed; the document needs only
// inline <style> (style-src 'unsafe-inline'), same-origin + data:/https: images
// (the encyclopedia embeds inline SVG diagrams and the cover logo embedded as a data: URI),
// and same-origin/data: fonts (the encyclopedia @font-face). Scripts are denied
// outright except a single per-response nonce used by the Markdown renderer's
// print button — the legacy encyclopedia HTML carries no scripts, so it gets no
// script-src at all (SEC-006's SVG <foreignObject> scripts are thereby inert).
function cspHeader(nonce?: string): string {
  const scriptSrc = nonce ? ` script-src 'nonce-${nonce}';` : "";
  return (
    "default-src 'none';" +
    " style-src 'unsafe-inline';" +
    " img-src 'self' data: https:;" +
    " font-src 'self' data:;" +
    scriptSrc +
    " base-uri 'none'; form-action 'none'"
  );
}

// ─── Dual-mode document renderer ──────────────────────────────────────────────
// Renders a Markdown deliverable as one artifact that works both ways:
//  • interactive web report — sticky TOC sidebar built from section headings
//  • print-ready document — cover block, page-break per section, light print CSS
// Raw HTML embedded in the markdown is escaped before rendering (defense in
// depth: deliverable content is AI-generated).

function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, "")
    .trim()
    .replace(/\s+/g, "-")
    .slice(0, 80);
}

function markdownToHtml(title: string, markdown: string, nonce: string): string {
  // Neutralize embedded raw HTML while preserving Markdown semantics.
  const safeSource = markdown.replace(/</g, "&lt;").replace(/>/g, "&gt;");

  // Collect headings for the TOC while assigning stable IDs.
  const toc: Array<{ depth: number; text: string; id: string }> = [];
  const seen = new Map<string, number>();
  const renderer = new marked.Renderer();
  renderer.heading = ({ tokens, depth }) => {
    const text = tokens.map((t) => ("text" in t ? (t as { text: string }).text : "")).join("");
    let id = slugify(text) || "section";
    const n = seen.get(id) ?? 0;
    seen.set(id, n + 1);
    if (n > 0) id = `${id}-${n}`;
    if (depth === 2 || depth === 3) toc.push({ depth, text, id });
    return `<h${depth} id="${id}">${text}</h${depth}>\n`;
  };
  // SEC-005: neutralise dangerous link schemes (javascript:, data:text/html, …)
  // that an LLM could emit from untrusted customer input. The inner text is
  // re-rendered so inline formatting (bold, code) inside links is preserved.
  renderer.link = ({ href, title: linkTitle, tokens }) => {
    const safe = escapeHtml(sanitizeHref(href));
    const text = renderer.parser.parseInline(tokens);
    const titleAttr = linkTitle ? ` title="${escapeHtml(linkTitle)}"` : "";
    return `<a href="${safe}"${titleAttr} rel="noopener noreferrer">${text}</a>`;
  };

  const body = marked.parse(safeSource, { renderer, gfm: true, breaks: false }) as string;

  const needsReview = /\[(VERIFY|REVIEW REQUIRED)\]/.test(markdown);
  const tocHtml = toc
    .map(
      (t) =>
        `<a class="toc-${t.depth === 2 ? "section" : "sub"}" href="#${t.id}">${escapeHtml(t.text)}</a>`,
    )
    .join("\n");

  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>${escapeHtml(title)}</title>
<style>
  /* NetworkEyes' colors and font, as in app/theme.css; this page cannot load that file. It follows the computer's
     light or dark theme, and prints light. */
  @font-face { font-family: "Figtree"; src: url("/figtree.woff2") format("woff2"); font-weight: 300 900; font-display: swap; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    color-scheme: light dark;
    --page: light-dark(#f9fafc, #121315); --card: light-dark(#ffffff, #1a1c20);
    --low: light-dark(#f4f6f9, #222429); --line: light-dark(#e4e6ec, #2d2f35);
    --ink: light-dark(#191a20, #f4f6f9); --ink-2: light-dark(#52555e, #bbbdc4);
    --primary: light-dark(#006569, #96d4d8); --on-primary: light-dark(#ffffff, #002d30);
    --soft: light-dark(#c3e8ea, #08494c); --on-soft: light-dark(#003638, #cfebec);
    --rail: light-dark(#dcf2f3, #17292a); --on-rail: light-dark(#003638, #cfebec);
    --pill: light-dark(#a5d9dc, #0d5c60); --on-pill: light-dark(#191a20, #ffffff);
    --warn: light-dark(#7a5200, #ffdfa6);
  }
  html { scroll-behavior: smooth; scroll-padding-top: 96px; }
  body {
    font-family: "Figtree", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    background: var(--page); color: var(--ink); font-size: 16px; line-height: 1.6;
  }
  :focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
  .toolbar {
    position: sticky; top: 0; z-index: 100; background: var(--page); border-bottom: 1px solid var(--line);
    padding: 12px 24px; display: flex; align-items: center; justify-content: space-between; gap: 16px;
  }
  .toolbar h1 { display: flex; align-items: center; gap: 12px; min-width: 0; font-size: 18px; font-weight: 600; }
  .toolbar h1 img { width: 40px; height: 40px; flex: none; }
  .toolbar h1 span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .btn-print {
    background: var(--primary); color: var(--on-primary); border: none; flex: none; min-height: 48px;
    padding: 8px 24px; border-radius: 24px; font: inherit; font-weight: 600; cursor: pointer;
  }
  .review-banner {
    width: calc(100% - 48px); max-width: 1352px; margin: 24px auto 0; padding: 12px 24px; font-size: 14px; font-weight: 600;
    background: var(--low); color: var(--warn); border: 1px solid currentColor; border-radius: 16px;
  }
  .layout { display: flex; max-width: 1400px; margin: 0 auto; gap: 24px; padding: 24px; }
  nav.toc {
    position: sticky; top: 96px; align-self: flex-start; flex: 0 0 280px;
    max-height: calc(100vh - 120px); overflow-y: auto;
    background: var(--rail); color: var(--on-rail); border-radius: 32px; padding: 24px 12px; font-size: 14px;
  }
  nav.toc .toc-title { font-size: 18px; font-weight: 600; margin: 0 12px 8px; }
  nav.toc a { display: block; color: inherit; text-decoration: none; padding: 8px 12px; border-radius: 16px; line-height: 1.4; }
  nav.toc a.toc-section { font-weight: 600; }
  nav.toc a.toc-sub { padding-left: 24px; }
  nav.toc a:hover { background: var(--pill); color: var(--on-pill); }
  main.doc {
    flex: 1; min-width: 0; background: var(--card); border: 1px solid var(--line); border-radius: 24px; padding: 40px 48px;
  }
  main.doc h1, main.doc h2, main.doc h3 { font-weight: 600; line-height: 1.25; letter-spacing: -0.01em; }
  main.doc h1 { font-size: 36px; margin-bottom: 16px; }
  main.doc h2 { font-size: 24px; margin: 40px 0 12px; }
  main.doc h3 { font-size: 18px; margin: 24px 0 8px; }
  main.doc p, main.doc li { max-width: 75ch; }
  main.doc p { margin: 12px 0; }
  main.doc ul, main.doc ol { margin: 12px 0 12px 24px; }
  main.doc blockquote { background: var(--soft); color: var(--on-soft); padding: 12px 24px; margin: 16px 0; border-radius: 16px; }
  main.doc code { font-family: ui-monospace, "Cascadia Mono", Consolas, monospace; font-size: 0.875em; background: var(--low); padding: 2px 4px; border-radius: 8px; }
  main.doc pre { background: var(--low); border: 1px solid var(--line); border-radius: 16px; padding: 16px; overflow-x: auto; margin: 16px 0; }
  main.doc pre code { background: none; padding: 0; }
  main.doc table { border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 14px; }
  main.doc th, main.doc td { border-bottom: 1px solid var(--line); padding: 8px 12px; text-align: left; vertical-align: top; }
  main.doc th { background: var(--low); font-weight: 600; }
  main.doc a { color: var(--primary); }
  main.doc hr { border: none; border-top: 1px solid var(--line); margin: 32px 0; }
  @media (max-width: 900px) { nav.toc { display: none; } main.doc { padding: 24px; } main.doc table { display: block; overflow-x: auto; } }
  @media (max-width: 600px) { .toolbar, .layout { padding-left: 16px; padding-right: 16px; } .review-banner { width: calc(100% - 32px); } main.doc h1 { font-size: 30px; } }
  @media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
  @media print {
    @page { size: A4; margin: 2cm 1.8cm; }
    :root { color-scheme: light; }
    .toolbar, nav.toc, .review-banner { display: none !important; }
    body { background: #fff; font-size: 11pt; }
    .layout { display: block; padding: 0; max-width: none; }
    main.doc { background: transparent; border: none; padding: 0; border-radius: 0; }
    main.doc p, main.doc li { max-width: none; }
    main.doc h1 { font-size: 30pt; margin-top: 30vh; }
    main.doc h2 { page-break-before: always; break-before: page; margin-top: 0; }
    main.doc h2, main.doc h3 { break-after: avoid; }
    main.doc table, main.doc pre, main.doc blockquote { page-break-inside: avoid; break-inside: avoid; }
    main.doc blockquote, main.doc th, main.doc code, main.doc pre { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
    main.doc a { text-decoration: none; }
  }
</style>
</head>
<body>
<div class="toolbar">
  <h1><img src="/logo.svg" alt=""><span>${escapeHtml(title)}</span></h1>
  <button class="btn-print" id="btn-print" type="button">Print / Save as PDF</button>
</div>
${needsReview ? `<div class="review-banner">This document contains [VERIFY] or [REVIEW REQUIRED] flags. It must be reviewed and approved by the engagement team before client delivery.</div>` : ""}
<div class="layout">
  <nav class="toc" aria-labelledby="toc-title"><p class="toc-title" id="toc-title">Contents</p>${tocHtml}</nav>
  <main class="doc">${body}</main>
</div>
<script nonce="${nonce}">document.getElementById("btn-print").addEventListener("click",function(){window.print();});</script>
</body>
</html>`;
}

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const session = await auth();
  if (!session?.user?.id) {
    return new NextResponse("Unauthorized", { status: 401 });
  }

  const { id } = await params;

  const deliverable = await prisma.deliverable.findUnique({
    where: { id },
    include: {
      engagement: {
        select: {
          members: { select: { userId: true } },
        },
      },
    },
  });

  if (!deliverable) {
    return new NextResponse("Not found", { status: 404 });
  }

  const isMember = deliverable.engagement.members.some(
    (m) => m.userId === session.user!.id,
  );
  if (!isMember) {
    return new NextResponse("Forbidden", { status: 403 });
  }

  if (deliverable.status === "RUNNING" || deliverable.status === "QUEUED") {
    return new NextResponse("This assessment is still being generated. Check its progress on the Deliverables page.", { status: 409 });
  }
  if (deliverable.status === "FAILED") {
    return new NextResponse("Generation of this assessment failed. Regenerate it from the Deliverables page.", { status: 409 });
  }

  if (!deliverable.content) {
    if (!deliverable.blobPath) {
      return new NextResponse("No content available for this deliverable.", {
        status: 404,
      });
    }
    const sasUrl = await generateSasUrl(deliverable.blobPath, 1);
    return NextResponse.redirect(sasUrl, { status: 302 });
  }

  const content = deliverable.content;
  // Legacy deliverables (pre-sectioned Comprehensive, encyclopedia editions)
  // stored complete HTML documents — serve those as-is.
  const isHtml =
    content.trimStart().startsWith("<!DOCTYPE") ||
    content.trimStart().startsWith("<html");

  if (isHtml) {
    // Legacy/encyclopedia HTML documents carry no scripts — deny script-src
    // entirely (no nonce) so any embedded/injected script (SEC-006) is inert.
    return new NextResponse(content, {
      headers: {
        "Content-Type": "text/html; charset=utf-8",
        "Content-Disposition": "inline",
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": cspHeader(),
      },
    });
  }

  const nonce = randomBytes(16).toString("base64");
  const html = markdownToHtml(deliverable.title, content, nonce);
  return new NextResponse(html, {
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Content-Disposition": "inline",
      "X-Content-Type-Options": "nosniff",
      "Content-Security-Policy": cspHeader(nonce),
    },
  });
}
