import { CanvasTexture, PlaneGeometry, SRGBColorSpace } from "three";

export const WIDTH = 1.5;
export const HEIGHT = 2.1;
export const CHUNKS = 5; // how many pieces a page is cut into
const LINES = 11;

// Curls a flat plane a little, so light falls across it like paper.
function curl(geometry) {
  const { position } = geometry.attributes;
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i);
    const y = position.getY(i);
    position.setZ(i, position.getZ(i) + 0.14 * x * x + 0.05 * y * y);
  }
  geometry.computeVertexNormals();
  return geometry;
}

// The page as horizontal strips. Side by side they look like one sheet.
export const chunkGeometries = Array.from({ length: CHUNKS }, (_, chunk) => {
  const height = HEIGHT / CHUNKS;
  const geometry = new PlaneGeometry(WIDTH, height, 20, 5);
  geometry.translate(0, HEIGHT / 2 - height * (chunk + 0.5), 0);
  const { uv } = geometry.attributes;
  for (let i = 0; i < uv.count; i++) {
    uv.setY(i, (uv.getY(i) + CHUNKS - 1 - chunk) / CHUNKS);
  }
  return curl(geometry);
});

// One row of thin slices, left to right. Drawing more slices moves the highlighter.
export const MARK_SLICES = 40;
export const MARK_WIDTH = WIDTH * 0.8;
const MARK_LINE = 4;
const lineTop = (line) => 0.27 + line * 0.06;
export const MARK_Y = HEIGHT / 2 - lineTop(MARK_LINE) * HEIGHT;

export function makeMarkGeometry() {
  const geometry = new PlaneGeometry(MARK_WIDTH, 0.13, MARK_SLICES, 1);
  geometry.translate(0, MARK_Y, 0.008);
  return curl(geometry);
}

// Draws the page: its real name on top, and grey bars standing in for the text.
export function makePage(name) {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 716;
  const pen = canvas.getContext("2d");
  pen.fillStyle = "#ffffff";
  pen.fillRect(0, 0, canvas.width, canvas.height);

  pen.fillStyle = "#13233a";
  pen.font = "700 46px 'Schibsted Grotesk Variable', sans-serif";
  const title = name.replace(/\.(pdf|docx|md|txt)$/i, "");
  pen.fillText(title.length > 17 ? `${title.slice(0, 16)}…` : title, 52, 112, 408);

  pen.fillStyle = "#c5d0d7";
  for (let line = 0; line < LINES; line++) {
    const length = line % 4 === 3 ? 0.45 : 0.72 + 0.08 * Math.sin(line * 7 + name.length);
    pen.fillRect(52, lineTop(line) * canvas.height - 7, length * canvas.width, 14);
  }

  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}
