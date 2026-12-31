export default function Message({ role, text, sources = [], latency }) {
  // Splitting on "[1]" keeps the citations in the list, so they can be highlighted.
  const parts = role === "assistant" ? text.split(/(\[\d+\])/) : [text];

  return (
    <article className={`message ${role}`}>
      <p>
        {parts.map((part, index) =>
          /^\[\d+\]$/.test(part) ? <mark key={index}>{part}</mark> : part
        )}
      </p>

      {sources.map((source) => (
        <details key={source.number}>
          <summary>
            <mark>[{source.number}]</mark> {source.document}
          </summary>
          <blockquote>{source.text}</blockquote>
        </details>
      ))}

      {latency && <small>Answered in {(latency / 1000).toFixed(1)} s</small>}
    </article>
  );
}
