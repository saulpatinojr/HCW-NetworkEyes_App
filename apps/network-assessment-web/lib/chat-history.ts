export type ChatMessage = { role: "user" | "assistant"; content: string };

// The API answers from the last 30 messages, each cut to 4,000 characters (MAX_MESSAGES and
// MAX_MESSAGE_CHARS in apps/network-assessment-api/routers/chat.py), and refuses a body over
// 1 MiB (body_limit.py). Sending only what it reads keeps a long conversation under that limit
// and changes nothing the model sees. Characters are counted as code points, as Python does.
export const CHAT_MAX_MESSAGES = 30;
export const CHAT_MAX_MESSAGE_CHARS = 4000;

// Cuts `text` to its first `max` code points, reading no further than that.
function firstCodePoints(text: string, max: number): string {
  let count = 0;
  let end = 0;
  for (const ch of text) {
    if (count === max) return text.slice(0, end);
    count += 1;
    end += ch.length;
  }
  return text;
}

// Only `role` and `content` are sent on: any other field a caller added is dropped.
export function trimChatHistory(messages: ChatMessage[]): ChatMessage[] {
  return messages
    .slice(-CHAT_MAX_MESSAGES)
    .map((m) => ({ role: m.role, content: firstCodePoints(m.content, CHAT_MAX_MESSAGE_CHARS) }));
}
