import { useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import { BackSide, Color, MathUtils } from "three";

import {
  CHUNKS,
  chunkGeometries,
  makeMarkGeometry,
  makePage,
  MARK_SLICES,
  MARK_WIDTH,
  MARK_Y,
} from "./paper";

const WHITE = new Color("#ffffff");
const MARKER = new Color("#ffd60a");

// One document on the ring. It drops in from above, comes apart into chunks while it
// is uploaded or searched, and steps forward to be highlighted when it is cited.
export default function Sheet({
  name,
  marked,
  cutting,
  leaving,
  index,
  angle,
  radius,
  searching,
  motion,
  ring, // shared: is the cited page at the front yet, and where should the pen be?
  isFront,
}) {
  const group = useRef();
  const chunks = useRef([]);
  const apart = useRef(0);
  const drawn = useRef(0);
  const page = useMemo(() => makePage(name), [name]);
  const mark = useMemo(makeMarkGeometry, []);

  useEffect(() => () => page.dispose(), [page]);
  useEffect(() => () => mark.dispose(), [mark]);

  useFrame(({ clock }, delta) => {
    const time = clock.elapsedTime;
    const step = Math.min(delta, 0.05); // no big jump after switching tabs
    const ease = (from, to, speed) => (motion ? MathUtils.damp(from, to, speed, step) : to);
    const { position, rotation, scale } = group.current;

    // Its place on the ring
    const chosen = marked && !searching;
    const distance = radius + (chosen ? 0.55 : 0);
    const bob = motion ? Math.sin(time * 0.9 + index * 1.7) * 0.07 : 0;
    const height = leaving ? 7 : bob + (chosen ? 0.12 : 0) + (cutting ? 0.35 : 0);
    position.x = ease(position.x, Math.sin(angle) * distance, 4);
    position.z = ease(position.z, Math.cos(angle) * distance, 4);
    position.y = ease(position.y, height, leaving ? 1.8 : 3.2);
    rotation.y = ease(rotation.y, angle, 4);
    rotation.z = ease(rotation.z, leaving ? 0.8 : 0, 3);
    scale.setScalar(ease(scale.x, chosen ? 1.12 : 1, 4));

    // Coming apart into chunks
    apart.current = ease(apart.current, motion && (cutting || searching) ? 1 : 0, 4.5);
    const amount = apart.current;
    chunks.current.forEach((chunk, i) => {
      const fromMiddle = (CHUNKS - 1) / 2 - i;
      chunk.position.set(
        Math.sin(time * 2.1 + i * 1.3 + index) * 0.2 * amount,
        fromMiddle * 0.17 * amount,
        Math.sin(time * 2.7 + i * 2 + index) * 0.22 * amount
      );
      chunk.rotation.set(0, Math.sin(time * 1.9 + i) * 0.28 * amount, 0);
      // While searching, light passes over the chunks as if each one is being read.
      const wave = Math.max(0, Math.sin(time * 5 - i * 0.9 - index * 1.4)) ** 4;
      chunk.children[0].material.color.lerpColors(WHITE, MARKER, wave * amount * 0.85);
    });

    // The highlighter mark
    if (!marked || searching) drawn.current = ease(drawn.current, 0, 10);
    else if (!motion) drawn.current = 1;
    else if (!isFront || ring.current.facing) {
      drawn.current = Math.min(1, drawn.current + step * 0.85);
    }
    // Every slice is 2 triangles, which is 6 corners.
    mark.setDrawRange(0, Math.round(drawn.current * MARK_SLICES) * 6);

    if (isFront) {
      ring.current.marking = chosen && motion && drawn.current < 1;
      ring.current.tip = [
        (drawn.current - 0.5) * MARK_WIDTH * scale.x,
        position.y + MARK_Y * scale.x,
        distance + 0.08,
      ];
    }
  });

  return (
    <group
      ref={group}
      position={[Math.sin(angle) * radius, motion ? 6 : 0, Math.cos(angle) * radius]}
      rotation-y={angle}
    >
      {chunkGeometries.map((geometry, i) => (
        <group key={i} ref={(chunk) => (chunks.current[i] = chunk)}>
          <mesh geometry={geometry} castShadow receiveShadow>
            <meshStandardMaterial map={page} roughness={0.85} />
          </mesh>
          {/* The blank back, so the text isn't seen mirrored through the page */}
          <mesh geometry={geometry}>
            <meshStandardMaterial color="#eef3f6" side={BackSide} roughness={0.9} />
          </mesh>
        </group>
      ))}
      <mesh geometry={mark}>
        <meshBasicMaterial color="#ffd60a" transparent opacity={0.6} depthWrite={false} />
      </mesh>
    </group>
  );
}
