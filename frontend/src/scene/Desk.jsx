import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useEffect, useRef, useState } from "react";
import { MathUtils } from "three";

import Flecks from "./Flecks";
import { input } from "./input";
import Pen from "./Pen";
import Sheet from "./Sheet";

const TURN = Math.PI * 2;
const LEAVE_TIME = 1200; // milliseconds a removed sheet has to fly away

// Keeps removed sheets around for a moment, so they can leave instead of vanishing.
function useLeavingSheets(sheets, motion) {
  const [shown, setShown] = useState(sheets);
  const names = sheets.map((sheet) => sheet.name).join("\n");

  useEffect(() => {
    const present = new Set(sheets.map((sheet) => sheet.name));
    setShown((previous) => [
      ...sheets,
      ...previous
        .filter((sheet) => motion && !present.has(sheet.name))
        .map((sheet) => ({ ...sheet, marked: false, leaving: true })),
    ]);
    const timer = setTimeout(() => setShown(sheets), LEAVE_TIME);
    return () => clearTimeout(timer);
  }, [names, motion]);

  // The list above only knows who is here. The latest details come from `sheets`.
  const latest = new Map(sheets.map((sheet) => [sheet.name, sheet]));
  return shown
    .filter((sheet) => sheet.leaving || latest.has(sheet.name))
    .map((sheet) => latest.get(sheet.name) ?? sheet);
}

function Ring({ sheets, searching, box, motion }) {
  const place = useRef();
  const turntable = useRef();
  const ring = useRef({ facing: false, marking: false, tip: [0, 0, 0] });
  const { viewport, size, invalidate } = useThree();

  const shown = useLeavingSheets(sheets, motion);
  const count = Math.max(sheets.length, 1);
  const radius = count === 1 ? 0 : Math.max(0.95, (count * 1.75) / TURN);
  const front = sheets.findIndex((sheet) => sheet.marked);

  // From pixels on the page to units in the scene
  const unit = viewport.width / size.width;
  const x = (box.left + box.width / 2 - size.width / 2) * unit;
  const y = (size.height / 2 - box.top - box.height / 2) * unit;
  const fit = Math.min(
    (box.width * unit) / (radius * 2 + 3),
    (box.height * unit) / 3.3,
    1.25
  );

  // Without motion nothing is drawn until asked, so ask after every change.
  useEffect(() => invalidate());

  useFrame(({ camera }, delta) => {
    const step = Math.min(delta, 0.05);
    const ease = (from, to, speed) => (motion ? MathUtils.damp(from, to, speed, step) : to);

    const { position, scale } = place.current;
    position.set(ease(position.x, x, 2.6), ease(position.y, y, 2.6), 0);
    scale.setScalar(ease(scale.x, fit, 2.6));

    // Turn the cited page to the front by the shortest way, or keep spinning slowly.
    const { rotation } = turntable.current;
    rotation.y += input.drag;
    input.drag = 0;
    if (front >= 0 && !searching) {
      const target = (-front / count) * TURN;
      const nearest = target + Math.round((rotation.y - target) / TURN) * TURN;
      rotation.y = ease(rotation.y, nearest, 3.5);
      ring.current.facing = Math.abs(rotation.y - nearest) < 0.06;
    } else {
      ring.current.facing = false;
      ring.current.marking = false;
      const swing = count === 1 ? Math.sin(performance.now() / 1500) * 0.35 : null;
      if (motion && swing !== null && !searching) rotation.y = ease(rotation.y, swing, 2);
      else if (motion) rotation.y += step * (searching ? 1.9 : 0.28);
    }

    // The camera follows the pointer a little, like leaning over to look.
    camera.position.x = ease(camera.position.x, motion ? input.x * 0.9 : 0, 2.5);
    camera.position.y = ease(camera.position.y, 1.1 - (motion ? input.y * 0.6 : 0), 2.5);
    camera.lookAt(0, 0, 0);
  });

  return (
    <group ref={place} position={[x, y, 0]} scale={fit}>
      <group ref={turntable}>
        {shown.map((sheet, index) => (
          <Sheet
            key={sheet.name}
            {...sheet}
            index={index}
            angle={(index / count) * TURN}
            radius={radius}
            isFront={index === front}
            searching={searching}
            motion={motion}
            ring={ring}
          />
        ))}
      </group>
      <Pen ring={ring} radius={radius} searching={searching} motion={motion} />
      {/* A floor that shows nothing except the shadows falling on it */}
      <mesh position={[0, -1.6, 0]} rotation-x={-Math.PI / 2} receiveShadow>
        <planeGeometry args={[14, 9]} />
        <shadowMaterial color="#13233a" opacity={0.22} />
      </mesh>
    </group>
  );
}

export default function Desk(props) {
  return (
    <Canvas
      flat // no colour grading, so white paper stays white
      shadows="percentage"
      dpr={[1, 1.5]}
      camera={{ position: [0, 1.1, 9], fov: 35 }}
      frameloop={props.motion ? "always" : "demand"}
    >
      <ambientLight intensity={1.7} />
      {/* From the viewer's side, so the page at the front is the brightest */}
      <directionalLight position={[0, 1, 9]} intensity={0.7} />
      <directionalLight
        castShadow
        position={[-2.5, 8, 6]}
        intensity={2}
        shadow-mapSize={[2048, 2048]}
        shadow-radius={5}
        shadow-bias={-0.0006}
        shadow-camera-left={-8}
        shadow-camera-right={8}
        shadow-camera-top={8}
        shadow-camera-bottom={-8}
      />
      <Flecks />
      <Ring {...props} />
    </Canvas>
  );
}
