import { useEffect, useState } from "react";

import { getSignupOptions } from "../api/client";
import MotionButton from "../components/MotionButton";
import { Spot } from "../scene";

const SHEETS = [
  { name: "Handbook" },
  { name: "Lease" },
  { name: "Lecture notes" },
  { name: "Warranty" },
  { name: "Minutes" },
  { name: "Recipes" },
  { name: "Travel plan" },
];

export default function LoginPage({ onLogIn, onSignUp, motion, toggleMotion }) {
  const [isNew, setIsNew] = useState(false);
  const [options, setOptions] = useState({ code_required: false, min_password_length: 12 });
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    getSignupOptions().then(setOptions).catch(() => {});
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    const details = Object.fromEntries(new FormData(event.target));
    setError("");
    setSending(true);
    try {
      await (isNew ? onSignUp : onLogIn)(details);
    } catch (problem) {
      setError(problem.message);
      setSending(false);
    }
  }

  function switchMode() {
    setIsNew(!isNew);
    setError("");
  }

  return (
    <main className="login">
      <div className="login-words">
        <h1>Ask My Docs</h1>
        <p>
          Ask your documents a question. Every answer <mark>marks the passage</mark> it
          came from.
        </p>
        <MotionButton motion={motion} toggleMotion={toggleMotion} />
      </div>

      <Spot sheets={SHEETS} searching={sending} />

      <form className="sheet login-form tilt" onSubmit={handleSubmit}>
        <h2>{isNew ? "Create your account" : "Log in"}</h2>

        <label>
          Username
          <input
            name="username"
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            pattern="[A-Za-z0-9_]{3,30}"
            title="3 to 30 letters, numbers or underscores"
            required
          />
        </label>

        <label>
          Password
          <input
            name="password"
            type="password"
            autoComplete={isNew ? "new-password" : "current-password"}
            minLength={isNew ? options.min_password_length : undefined}
            maxLength={128}
            required
          />
          {isNew && (
            <small>
              At least {options.min_password_length} characters. It can't be reset, so
              save it in a password manager.
            </small>
          )}
        </label>

        {isNew && options.code_required && (
          <label>
            Invite code
            <input name="code" autoComplete="off" maxLength={100} required />
          </label>
        )}

        <p className="error" role="alert">{error}</p>

        <button disabled={sending}>{isNew ? "Create account" : "Log in"}</button>
        <button type="button" className="link" onClick={switchMode}>
          {isNew ? "I already have an account" : "I'm new here"}
        </button>
      </form>
    </main>
  );
}
