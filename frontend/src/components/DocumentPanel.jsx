import { useState } from "react";

export default function DocumentPanel({ documents, status, busy, upload, remove }) {
  const [confirming, setConfirming] = useState(null);

  async function handleFiles(event) {
    const input = event.target;
    await upload([...input.files]);
    input.value = ""; // so the same file can be chosen again
  }

  async function handleSample() {
    const response = await fetch("/sample-handbook.md");
    await upload([new File([await response.text()], "sample-handbook.md")]);
  }

  function handleDelete(name) {
    if (confirming === name) remove(name);
    setConfirming(confirming === name ? null : name);
  }

  return (
    <section className="documents">
      <h2>Your documents</h2>
      <ul>
        {documents.map((name) => (
          <li key={name}>
            <span>{name}</span>
            <button
              className="link"
              aria-label={`Delete ${name}`}
              disabled={busy}
              onClick={() => handleDelete(name)}
              onBlur={() => setConfirming(null)}
            >
              {confirming === name ? "Delete for good?" : "Delete"}
            </button>
          </li>
        ))}
      </ul>

      <div className="actions">
        <label className="button">
          Add files
          {/* No "accept": many phones don't know .md and would grey those files out */}
          <input type="file" multiple disabled={busy} onChange={handleFiles} />
        </label>
        <button className="secondary" onClick={handleSample} disabled={busy}>
          Use the sample handbook
        </button>
      </div>
      <p className="status" role="status">{status}</p>
      <small>PDF, Word (.docx), text or Markdown. Only you can see them.</small>
    </section>
  );
}
