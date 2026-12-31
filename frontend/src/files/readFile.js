const MAX_BYTES = 20_000_000;
const MAX_LETTERS = 200_000; // the server refuses anything longer

// Returns the text of a file. PDF and Word files are read here in the browser, so a
// harmful or huge one never reaches the server.
export async function readFile(file) {
  const [, type] = file.name.toLowerCase().match(/\.(pdf|docx|doc|txt|md)$/) ?? [];
  if (!type) throw new Error(`${file.name} isn't a PDF, Word, .txt or .md file.`);
  if (type === "doc") {
    throw new Error(`${file.name} is an old Word file. Save it as .docx or PDF first.`);
  }
  // Checked before reading, so a phone doesn't run out of memory.
  if (file.size > MAX_BYTES) throw new Error(`${file.name} is too big. The limit is 20 MB.`);

  let text;
  if (type === "pdf") {
    // The newest feature the PDF reader needs. Browsers have it since early 2024.
    if (!Promise.withResolvers) {
      throw new Error("This browser is too old to read PDFs. Update it, or use a .txt file.");
    }
    // The PDF reader is large, so it only loads when somebody picks a PDF.
    const { readPdf } = await import("./readPdf");
    text = await readPdf(file, MAX_LETTERS);
  } else if (type === "docx") {
    const { readWord } = await import("./readWord");
    text = await readWord(file);
  } else {
    text = await file.text();
  }

  if (text.length > MAX_LETTERS) {
    throw new Error(`${file.name} is too long. Split it into files of about 60 pages.`);
  }
  return text;
}
