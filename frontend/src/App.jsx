import { useAccount } from "./hooks/useAccount";
import { useMotion } from "./hooks/useMotion";
import LoginPage from "./pages/LoginPage";
import Workspace from "./pages/Workspace";
import { SceneProvider } from "./scene";

export default function App() {
  const { account, logIn, signUp, logOut } = useAccount();
  const motion = useMotion();

  // One scene for both pages, so the papers fly from one to the other.
  return (
    <SceneProvider motion={motion.motion}>
      {account === undefined && <p className="loading">Opening your desk…</p>}
      {account === null && <LoginPage onLogIn={logIn} onSignUp={signUp} {...motion} />}
      {account && (
        <Workspace username={account.username} onLogOut={logOut} {...motion} />
      )}
    </SceneProvider>
  );
}
