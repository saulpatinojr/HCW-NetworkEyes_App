import { auth } from "@/lib/auth";
import { prisma } from "@/lib/prisma";
import { sanitizeBackendDetail } from "@/lib/summarize-error";
import { apiHeaders } from "@/lib/api-client";
import { checkRateLimit } from "@/lib/rate-limit";
import { trimChatHistory, type ChatMessage } from "@/lib/chat-history";
import { NextResponse } from "next/server";

// Proxy to the network-assessment-api chat router (Phase G). Auth + membership are enforced
// here; the internal API is only reachable server-side via NETWORK_ASSESSMENT_API_INTERNAL_URL
// (same pattern as lib/metrics-api.ts).

// A conversation is a question every few seconds at most: 20 questions a minute per user.
const CHAT_RATE_LIMIT = 20;
const CHAT_RATE_WINDOW_MS = 60_000;

export async function POST(
  req: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const session = await auth();
  if (!session?.user?.id) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const { id } = await params;

  const engagement = await prisma.engagement.findUnique({
    where: { id },
    include: { members: true },
  });
  if (!engagement) {
    return NextResponse.json({ error: "Not found" }, { status: 404 });
  }
  const isMember = engagement.members.some((m) => m.userId === session.user!.id);
  if (!isMember) {
    return NextResponse.json({ error: "Forbidden" }, { status: 403 });
  }

  // Each question is a paid call to the AI engine, so one user cannot send them without limit.
  // Checked after membership, so only a member's own questions count against the member.
  const isAllowed = await checkRateLimit(session.user.id, "engagementChat", CHAT_RATE_LIMIT, CHAT_RATE_WINDOW_MS);
  if (!isAllowed) {
    return NextResponse.json(
      { error: "Too many questions in a short time. Wait a minute and ask again." },
      { status: 429, headers: { "Retry-After": String(CHAT_RATE_WINDOW_MS / 1000) } },
    );
  }

  const apiUrl = process.env.NETWORK_ASSESSMENT_API_INTERNAL_URL;
  if (!apiUrl) {
    return NextResponse.json(
      { error: "Copilot backend is not configured (NETWORK_ASSESSMENT_API_INTERNAL_URL unset)." },
      { status: 503 },
    );
  }

  let messages: ChatMessage[];
  try {
    const body = (await req.json()) as { messages?: ChatMessage[] };
    messages = (body.messages ?? []).filter(
      (m) => (m.role === "user" || m.role === "assistant") && typeof m.content === "string",
    );
  } catch {
    return NextResponse.json({ error: "Invalid JSON body" }, { status: 400 });
  }
  if (messages.length === 0) {
    return NextResponse.json({ error: "messages must not be empty" }, { status: 422 });
  }

  try {
    const res = await fetch(`${apiUrl}/chat/${encodeURIComponent(id)}`, {
      method: "POST",
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ messages: trimChatHistory(messages) }),
      cache: "no-store",
      signal: AbortSignal.timeout(90_000),
    });

    const data: unknown = await res.json().catch(() => null);
    if (!res.ok) {
      const rawDetail =
        data && typeof data === "object" && "detail" in data
          ? String((data as { detail: unknown }).detail)
          : null;
      // Never forward raw backend detail verbatim: bound it to a single line.
      const detail = sanitizeBackendDetail(rawDetail, `Copilot request failed (${res.status}).`);
      return NextResponse.json({ error: detail }, { status: res.status });
    }
    return NextResponse.json(data, { headers: { "Cache-Control": "no-store" } });
  } catch {
    return NextResponse.json(
      { error: "Copilot backend is unreachable. Try again shortly." },
      { status: 502 },
    );
  }
}
