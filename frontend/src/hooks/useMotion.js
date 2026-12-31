import { useEffect, useState } from "react";

const KEY = "motion";

// Starts with what the computer's settings ask for, then remembers the user's choice.
export function useMotion() {
  const [motion, setMotion] = useState(() => {
    const saved = localStorage.getItem(KEY);
    if (saved) return saved === "on";
    return !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  });

  useEffect(() => {
    document.documentElement.dataset.motion = motion ? "on" : "off"; // read by the CSS
  }, [motion]);

  function toggleMotion() {
    localStorage.setItem(KEY, motion ? "off" : "on");
    setMotion(!motion);
  }

  return { motion, toggleMotion };
}
