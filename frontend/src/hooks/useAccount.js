import { useEffect, useState } from "react";

import * as api from "../api/client";

// Owns who is logged in. `account` is undefined while checking, null when logged out.
export function useAccount() {
  const [account, setAccount] = useState(undefined);

  useEffect(() => {
    const forget = () => setAccount(null);
    window.addEventListener("logged-out", forget);
    api.getAccount().then(setAccount).catch(forget);
    return () => window.removeEventListener("logged-out", forget);
  }, []);

  return {
    account,
    logIn: async (details) => setAccount(await api.logIn(details)),
    signUp: async (details) => setAccount(await api.signUp(details)),
    logOut: async () => {
      await api.logOut();
      setAccount(null);
    },
  };
}
