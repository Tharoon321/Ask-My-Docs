import {
  Component,
  createContext,
  lazy,
  Suspense,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";

import { input, trackPointer } from "./input";

// The 3D library is large, so it loads after the page is already usable.
const Desk = lazy(() => import("./Desk"));

// The scene is decoration. If the browser can't do 3D, carry on without it.
class IgnoreErrors extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    return this.state.failed ? null : this.props.children;
  }
}

const SetScene = createContext(() => {});

// Draws one 3D scene behind the whole app. Pages control it by rendering a <Spot>.
export function SceneProvider({ motion, children }) {
  const [scene, setScene] = useState(null);
  useEffect(trackPointer, []);

  return (
    <SetScene.Provider value={setScene}>
      <div className="stage" aria-hidden="true">
        <IgnoreErrors>
          <Suspense fallback={null}>
            {scene && <Desk {...scene} motion={motion} />}
          </Suspense>
        </IgnoreErrors>
      </div>
      {children}
    </SetScene.Provider>
  );
}

// An empty area of a page. The papers fly to wherever it is, and dragging spins them.
export function Spot({ sheets, searching, children }) {
  const area = useRef();
  const setScene = useContext(SetScene);

  // Runs after every render of the page. It can't loop: changing the scene redraws
  // SceneProvider, but not the pages inside it.
  useEffect(() => {
    function place() {
      const { left, top, width, height } = area.current.getBoundingClientRect();
      const box = { left, top: top + window.scrollY, width, height };
      setScene({ sheets, searching, box });
    }
    const observer = new ResizeObserver(place); // also calls place() straight away
    observer.observe(area.current);
    window.addEventListener("resize", place);
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", place);
    };
  });

  function handleDrag(event) {
    if (event.buttons) input.drag += event.movementX * 0.008;
  }

  return (
    <div className="spot" ref={area} onPointerMove={handleDrag}>
      {children}
    </div>
  );
}
