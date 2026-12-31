export default function Message({ role, text, sources = [], latency }) {
  return (
    <article className={`message ${role}`}>
      <p>{text}</p>

      {sources.map((source) => (
        <details key={source.number}>
          <summary>
            [{source.number}] {source.document}
          </summary>
          <blockquote>{source.text}</blockquote>
        </details>
      ))}

      {latency && <small>Answered in {(latency / 1000).toFixed(1)} s</small>}
    </article>
  );
}
