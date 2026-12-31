import { useFrame, useThree } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import { Color, DoubleSide, Object3D } from "three";

const COUNT = 70;
const helper = new Object3D();

// Tiny scraps of paper drifting through the whole page, which give it depth.
export default function Flecks() {
  const mesh = useRef();
  const viewport = useThree((state) => state.viewport);
  const scraps = useMemo(
    () =>
      Array.from({ length: COUNT }, () => ({
        x: Math.random() - 0.5,
        y: Math.random(),
        z: -5 + Math.random() * 6,
        size: 0.04 + Math.random() * 0.07,
        speed: 0.02 + Math.random() * 0.03,
        turn: Math.random() * 6,
      })),
    []
  );

  useLayoutEffect(() => {
    scraps.forEach((_, i) => {
      mesh.current.setColorAt(i, new Color(i % 6 === 0 ? "#ffd60a" : "#ffffff"));
    });
    mesh.current.instanceColor.needsUpdate = true;
  }, [scraps]);

  useFrame(({ clock }) => {
    const time = clock.elapsedTime;
    scraps.forEach(({ x, y, z, size, speed, turn }, i) => {
      const fallen = (y + time * speed) % 1; // goes back to the top at the bottom
      helper.position.set(
        x * viewport.width * 1.7 + Math.sin(time * 0.5 + turn) * 0.25,
        (0.5 - fallen) * viewport.height * 1.7,
        z
      );
      helper.rotation.set(turn + time * 0.6, turn * 2 + time * 0.4, turn);
      helper.scale.set(size, size * 1.4, 1);
      helper.updateMatrix();
      mesh.current.setMatrixAt(i, helper.matrix);
    });
    mesh.current.instanceMatrix.needsUpdate = true;
  });

  return (
    <instancedMesh ref={mesh} args={[null, null, COUNT]} frustumCulled={false}>
      <planeGeometry />
      <meshStandardMaterial side={DoubleSide} />
    </instancedMesh>
  );
}
