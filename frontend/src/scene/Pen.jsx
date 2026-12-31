import { useFrame } from "@react-three/fiber";
import { useRef } from "react";
import { MathUtils } from "three";

// A highlighter pen. The tip is at the origin, so moving the group moves the tip.
export default function Pen({ ring, radius, searching, motion }) {
  const pen = useRef();

  useFrame(({ clock }, delta) => {
    const time = clock.elapsedTime;
    const { marking, tip } = ring.current;
    const { position, rotation } = pen.current;

    let target = [radius + 1.15, -0.75, 0.7]; // resting beside the ring
    let lean = [0.25, 0, -0.35];
    if (searching && motion) {
      target = [Math.sin(time * 2.6) * (radius + 0.4), Math.sin(time * 5.2) * 0.5, radius + 1];
      lean = [0.75, 0, -0.45 + Math.cos(time * 2.6) * 0.35];
    } else if (marking) {
      target = tip;
      lean = [0.8, 0, -0.5];
    } else if (motion) {
      target[1] += Math.sin(time * 1.1) * 0.1;
      lean[1] = time * 0.5;
    }

    const speed = marking ? 14 : 5;
    const ease = (from, to) =>
      motion ? MathUtils.damp(from, to, speed, Math.min(delta, 0.05)) : to;
    position.set(
      ease(position.x, target[0]),
      ease(position.y, target[1]),
      ease(position.z, target[2])
    );
    rotation.set(
      ease(rotation.x, lean[0]),
      ease(rotation.y, lean[1]),
      ease(rotation.z, lean[2])
    );
  });

  return (
    <group ref={pen} position={[radius + 1.15, -0.75, 0.7]}>
      <mesh position={[0, 0.06, 0]} castShadow>
        <boxGeometry args={[0.1, 0.13, 0.05]} />
        <meshStandardMaterial color="#e8b800" />
      </mesh>
      <mesh position={[0, 0.2, 0]} castShadow>
        <cylinderGeometry args={[0.13, 0.07, 0.16, 24]} />
        <meshStandardMaterial color="#13233a" roughness={0.5} />
      </mesh>
      <mesh position={[0, 0.8, 0]} castShadow>
        <cylinderGeometry args={[0.16, 0.14, 1.05, 32]} />
        <meshStandardMaterial color="#ffd60a" roughness={0.35} />
      </mesh>
      <mesh position={[0, 1.4, 0]} castShadow>
        <cylinderGeometry args={[0.13, 0.16, 0.16, 32]} />
        <meshStandardMaterial color="#13233a" roughness={0.5} />
      </mesh>
    </group>
  );
}
