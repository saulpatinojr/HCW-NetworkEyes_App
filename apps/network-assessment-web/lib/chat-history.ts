export type ChatMessage = { role: "user" | "assistant"; content: string };

// The API answers from the last 30 messages, each cut to 4,000 characters (MAX_MESSAGES and
// MAX_MESSAGE_CHARS in apps/network-assessment-api/routers/chat.py), and refuses a body over
// 1 MiB (body_limit.py). Sending only what it reads keeps a long conversation under that limit
// and changes nothing the model sees. Characters are counted as code points, as Python does.
export const CHAT_MAX_MESSAGES = 30;
export const CHAT_MAX_MESSAGE_CHARS = 4000;

export function trimChatHistory(messages: ChatMessage[]): ChatMessage[] {
  return messages.slice(-CHAT_MAX_MESSAGES).map((m) => {
    const chars = Array.from(m.content);
    return chars.length > CHAT_MAX_MESSAGE_CHARS
      ? { role: m.role, content: chars.slice(0, CHAT_MAX_MESSAGE_CHARS).join("") }
      : m;
  });
}
