// The "legacy" build also works in older phone browsers.
import { getDocument, GlobalWorkerOptions } from "pdfjs-dist/legacy/build/pdf.min.mjs";
import workerUrl from "pdfjs-dist/legacy/build/pdf.worker.min.mjs?url";

// The reading happens in a worker, a second thread, so the page doesn't freeze.
GlobalWorkerOptions.workerSrc = workerUrl;

// Returns the text of all pages. Stops early once there is more than maxLetters.
export async function readPdf(file, maxLetters) {
  const task = getDocument({ data: await file.arrayBuffer() });
  try {
    const pdf = await task.promise;
    let text = "";
    for (let number = 1; number <= pdf.numPages && text.length <= maxLetters; number++) {
      const page = await pdf.getPage(number);
      const { items } = await page.getTextContent();
      text += items.map((item) => item.str + (item.hasEOL ? "\n" : "")).join("") + "\n\n";
    }
    // Some PDFs contain broken characters that a database can't store.
    text = text.replace(/[\0\p{Surrogate}]/gu, "").trim();
    if (!text) {
      throw new Error(`${file.name} has no text in it. It may be a scan or a photo.`);
    }
    return text;
  } catch (error) {
    if (error.name === "PasswordException") {
      throw new Error(`${file.name} is locked with a password. Upload an unlocked copy.`);
    }
    if (error.name === "InvalidPDFException") {
      throw new Error(`${file.name} is damaged or isn't really a PDF.`);
    }
    throw error;
  } finally {
    task.destroy();
  }
}
