import React, { useState } from "react";
import { Brand, Campus, api } from "./ui";
import { ArrowRight, ShieldCheck } from "lucide-react";
export default function Auth({ refresh, fail }) {
  const [mode, set] = useState("login"),
    [demo, code] = useState(""),
    [busy, wait] = useState(false);
  async function submit(e) {
    e.preventDefault();
    wait(true);
    try {
      const { data } = await api.post(
        "/auth/" + mode,
        Object.fromEntries(new FormData(e.target)),
      );
      if (mode === "register") {
        code(data.developmentCode);
        set("verify");
      }
      if (mode === "verify") {
        set("login");
        fail("Email verified. Sign in to continue.");
      }
      if (mode === "login") await refresh();
    } catch (e) {
      fail(e);
    } finally {
      wait(false);
    }
  }
  return (
    <main className="auth">
      <aside>
        <Brand />
        <div>
          <small>UNIVERSITY HOUSING</small>
          <h1>
            Find your room.
            <br />
            Meet your floor.
          </h1>
          <p>
            Explore available seats, plan with friends and track your allocation
            in one place.
          </p>
        </div>
        <Campus />
      </aside>
      <section>
        <form onSubmit={submit}>
          <div className="mark">
            <ShieldCheck />
          </div>
          <h1>
            {
              {
                login: "Welcome back",
                register: "Student registration",
                verify: "Verify your email",
              }[mode]
            }
          </h1>
          <p>
            {mode === "login"
              ? "Sign in to your campus housing account."
              : mode === "verify"
                ? "If your details match, use the code sent to your email within 10 minutes."
                : "Enter the details on your university record."}
          </p>
          <label>
            College email
            <input
              type="email"
              required
              name="email"
              placeholder="you@campus.edu"
            />
          </label>
          {mode !== "login" && (
            <label>
              Enrollment number
              <input required name="enrollment" />
            </label>
          )}
          {mode === "verify" && (
            <label>
              Verification code {demo && " · Development code " + demo}
              <input required name="otp" pattern="[0-9]{6}" />
            </label>
          )}
          {mode !== "register" && (
            <label>
              {mode === "login" ? "Password" : "New password · 12+ characters"}
              <input
                required
                type="password"
                name="password"
                minLength={mode === "verify" ? 12 : 1}
              />
            </label>
          )}
          <button disabled={busy}>
            {busy
              ? "Please wait…"
              : mode === "login"
                ? "Sign in"
                : mode === "register"
                  ? "Send code"
                  : "Verify account"}{" "}
            <ArrowRight size={18} />
          </button>
          <button
            type="button"
            className="plain"
            onClick={() => set(mode === "login" ? "register" : "login")}
          >
            {mode === "login"
              ? "New student? Register here"
              : "Back to sign in"}
          </button>
        </form>
      </section>
    </main>
  );
}
