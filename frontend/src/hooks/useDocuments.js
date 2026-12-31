import { useEffect, useState } from "react";

import { deleteDocument, listDocuments, uploadDocument } from "../api/client";
import { readFile } from "../files/readFile";

const LONG = 60_000; // letters. The free AI plan slows down somewhere above this.

// Owns the document list: loading it, uploading new files and deleting old ones.
export function useDocuments() {
  const [documents, setDocuments] = useState([]);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const [processing, setProcessing] = useState(null); // the file being uploaded

  useEffect(() => {
    listDocuments()
      .then(setDocuments)
      .catch((error) => setStatus(error.message));
  }, []);

  async function run(action) {
    setBusy(true);
    try {
      await action();
    } catch (error) {
      setStatus(error.message);
    } finally {
      setProcessing(null);
      setBusy(false);
    }
  }

  const upload = (files) =>
    run(async () => {
      for (const file of files) {
        const { name } = file;
        setProcessing(name);
        setStatus(`Processing ${name}…`);
        const text = await readFile(file);
        if (text.length > LONG) {
          setStatus(`Processing ${name}… It's long, so this can take a few minutes.`);
        }
        const { chunks } = await uploadDocument(name, text);
        setDocuments(await listDocuments());
        setStatus(`Added ${name} (${chunks} ${chunks === 1 ? "chunk" : "chunks"})`);
      }
    });

  const remove = (name) =>
    run(async () => {
      await deleteDocument(name);
      setDocuments(await listDocuments());
      setStatus(`Deleted ${name}`);
    });

  return { documents, status, busy, processing, upload, remove };
}
