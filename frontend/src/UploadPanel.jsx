import { useEffect, useState } from "react";

import { listDocuments, uploadDocument } from "./api";

export default function UploadPanel() {
  const [documents, setDocuments] = useState([]);
  const [status, setStatus] = useState("");
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    listDocuments()
      .then(setDocuments)
      .catch((error) => setStatus(error.message));
  }, []);

  async function upload(files) {
    setUploading(true);
    try {
      for (const { name, text } of files) {
        setStatus(`Processing ${name}…`);
        const { chunks } = await uploadDocument(name, text);
        setStatus(`Added ${name} (${chunks} ${chunks === 1 ? "chunk" : "chunks"})`);
      }
      setDocuments(await listDocuments());
    } catch (error) {
      setStatus(error.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleFiles(event) {
    const input = event.target;
    const files = await Promise.all(
      [...input.files].map(async (file) => ({ name: file.name, text: await file.text() }))
    );
    await upload(files);
    input.value = ""; // so the same file can be chosen again
  }

  async function handleSample() {
    const response = await fetch("/sample-handbook.md");
    await upload([{ name: "sample-handbook.md", text: await response.text() }]);
  }

  return (
    <aside className="panel">
      <h2>Documents</h2>
      <p className="muted">Text or Markdown files. Everyone using this demo shares them.</p>

      <label className="button">
        Choose files
        <input
          type="file"
          accept=".txt,.md"
          multiple
          disabled={uploading}
          onChange={handleFiles}
        />
      </label>
      <button className="secondary" onClick={handleSample} disabled={uploading}>
        Use the sample handbook
      </button>

      <p className="status" role="status">{status}</p>
      <ul>
        {documents.map((name) => (
          <li key={name}>{name}</li>
        ))}
      </ul>
    </aside>
  );
}
