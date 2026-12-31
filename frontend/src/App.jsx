import { useEffect, useRef, useState } from "react";

import { askQuestion } from "./api";
import Message from "./Message";
import UploadPanel from "./UploadPanel";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, loading]);

  const addMessage = (message) => setMessages((previous) => [...previous, message]);

  async function handleSubmit(event) {
    event.preventDefault();
    const text = question.trim();
    if (!text || loading) return;

    addMessage({ role: "user", text });
    setQuestion("");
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

  return (
    <div className="layout">
      <UploadPanel />

      <main className="panel chat">
        <h1>Ask My Docs</h1>

        <div className="messages" aria-live="polite">
          {messages.length === 0 && (
            <p className="muted">
              Add a document, then ask a question about it. Every answer shows the
              passages it came from.
            </p>
          )}
          {messages.map((message, index) => (
            <Message key={index} {...message} />
          ))}
          {loading && <p className="muted">Searching your documents…</p>}
          <div ref={bottomRef} />
        </div>

        <form onSubmit={handleSubmit}>
          <input
            aria-label="Your question"
            placeholder="Ask a question about your documents"
            maxLength={1000}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
          />
          <button disabled={loading || !question.trim()}>Ask</button>
        </form>
      </main>
    </div>
  );
}
