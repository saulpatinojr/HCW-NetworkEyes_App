import { describe, expect, it } from "vitest";
import { CHAT_MAX_MESSAGE_CHARS, CHAT_MAX_MESSAGES, trimChatHistory, type ChatMessage } from "./chat-history";

describe("trimChatHistory", () => {
  it("keeps the last messages and cuts each one by code points, as the API does", () => {
    const messages: ChatMessage[] = Array.from({ length: CHAT_MAX_MESSAGES + 5 }, (_, i) => ({
      role: "user",
      content: `${i}`,
    }));
    const trimmed = trimChatHistory(messages);
    expect(trimmed).toHaveLength(CHAT_MAX_MESSAGES);
    expect(trimmed[0].content).toBe("5");

    const astral = "\u{1F600}".repeat(CHAT_MAX_MESSAGE_CHARS + 10);
    const [cut] = trimChatHistory([{ role: "assistant", content: astral }]);
    expect(Array.from(cut.content)).toHaveLength(CHAT_MAX_MESSAGE_CHARS);
    expect(cut.content).toBe("\u{1F600}".repeat(CHAT_MAX_MESSAGE_CHARS));
  });

  it("leaves a short message whole", () => {
    expect(trimChatHistory([{ role: "user", content: "hi" }])).toEqual([{ role: "user", content: "hi" }]);
  });

  it("sends only role and content, whatever else a caller put on a message", () => {
    const withExtra = { role: "user", content: "hi", metadata: "x".repeat(2_000_000) } as unknown as ChatMessage;
    expect(trimChatHistory([withExtra])).toEqual([{ role: "user", content: "hi" }]);
  });
});
