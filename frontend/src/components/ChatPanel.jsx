import { useEffect, useRef, useState } from "react";

import Message from "./Message";

export default function ChatPanel({ messages, loading, ask }) {
  const [question, setQuestion] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, loading]);

  function handleSubmit(event) {
    event.preventDefault();
    const text = question.trim();
    if (!text || loading) return;
    setQuestion("");
    ask(text);
  }

  return (
    <main className="sheet chat">
      <div className="messages" aria-live="polite">
        {messages.length === 0 && (
          <div className="empty">
            <h1>What do you want to find?</h1>
            <p>Ask in your own words. You don't need the exact words in the document.</p>
          </div>
        )}
        {messages.map((message, index) => (
          <Message key={index} {...message} />
        ))}
        {loading && <p className="searching">Searching your documents…</p>}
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
  );
}
