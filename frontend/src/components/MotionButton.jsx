export default function MotionButton({ motion, toggleMotion }) {
  return (
    <button type="button" className="link" aria-pressed={motion} onClick={toggleMotion}>
      {motion ? "Turn motion off" : "Turn motion on"}
    </button>
  );
}
