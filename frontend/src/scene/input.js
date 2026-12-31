// Where the pointer is (-1 to 1 on each axis), and how far the ring was just dragged.
// A plain object, because it is read 60 times a second and must not re-render React.
export const input = { x: 0, y: 0, drag: 0 };

export function trackPointer() {
  function handleMove(event) {
    input.x = (event.clientX / window.innerWidth) * 2 - 1;
    input.y = (event.clientY / window.innerHeight) * 2 - 1;
    // The CSS uses the same numbers to tilt the login form.
    document.documentElement.style.setProperty("--pointer-x", input.x.toFixed(3));
    document.documentElement.style.setProperty("--pointer-y", input.y.toFixed(3));
  }
  window.addEventListener("pointermove", handleMove);
  return () => window.removeEventListener("pointermove", handleMove);
}
