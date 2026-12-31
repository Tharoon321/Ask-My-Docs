import { unzipSync } from "fflate";

// A .docx is a zip of XML files. These are the ones that hold what the author wrote.
const TEXT_PARTS = /^word\/(document\d*|footnotes|endnotes)\.xml$/;
const MAX_XML_BYTES = 50_000_000;

// Settings, and second copies: where moved text used to be, and text boxes for old Word.
const SKIP = new Set(["pPr", "rPr", "moveFrom", "Fallback"]);

export async function readWord(file) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  if (bytes[0] === 0xd0 && bytes[1] === 0xcf) {
    // Both of these are stored in Microsoft's older format instead of a zip.
    throw new Error(
      `${file.name} is locked with a password or is an old Word file. Save it as a PDF.`
    );
  }

  const parts = unzip(file.name, bytes);
  const names = Object.keys(parts).sort(); // document, then endnotes and footnotes
  if (!names[0]?.startsWith("word/document")) {
    throw new Error(`${file.name} is damaged or isn't really a Word file.`);
  }
  const text = names.map((name) => readXml(parts[name])).join("\n").trim();
  if (!text) throw new Error(`${file.name} has no text in it. It may only hold pictures.`);
  return text;
}

function unzip(name, bytes) {
  let tooBig = false;
  let parts = {};
  try {
    parts = unzipSync(bytes, {
      filter: (part) => {
        if (!TEXT_PARTS.test(part.name)) return false;
        // A small zip can unpack to something enormous, so look at the size first.
        if (part.originalSize > MAX_XML_BYTES) tooBig = true;
        return !tooBig;
      },
    });
  } catch {
    // Not a zip. The caller finds no document in it and says so.
  }
  if (tooBig) throw new Error(`${name} is too big to read.`);
  return parts;
}

function readXml(bytes) {
  const xml = new DOMParser().parseFromString(
    new TextDecoder().decode(bytes),
    "application/xml"
  );
  return readNode(xml.documentElement);
}

function readNode(node) {
  const name = node.localName;
  if (SKIP.has(name)) return "";
  if (name === "t") return node.textContent;
  if (name === "tab") return "\t";
  if (name === "br" || name === "cr") return "\n";
  if (name === "noBreakHyphen") return "-";

  const inside = [...node.children].map(readNode);
  // One line per table row, so a value stays next to its label.
  if (name === "tr") return inside.map((cell) => cell.trim()).filter(Boolean).join(" | ") + "\n";
  if (name === "p") return inside.join("") + "\n";
  return inside.join("");
}
