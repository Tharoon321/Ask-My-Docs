import { useState } from "react";

import { askQuestion } from "../api/client";

// Owns the conversation: the messages so far, and sending a new question.
export function useChat() {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  const addMessage = (message) => setMessages((previous) => [...previous, message]);

  async function ask(text) {
    addMessage({ role: "user", text });
    setLoading(true);
    try {
      const { answer, sources, latency_ms } = await askQuestion(text);
      addMessage({ role: "assistant", text: answer, sources, latency: latency_ms });
    } catch (error) {
      addMessage({ role: "error", text: error.message });
    } finally {
      setLoading(false);
    }
  }

  return { messages, loading, ask };
}
