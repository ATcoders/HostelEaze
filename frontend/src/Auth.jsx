import React, { useState, useEffect } from "react";
import { Brand, Campus, api } from "./ui";
import { ArrowRight, ShieldCheck } from "lucide-react";
export default function Auth({ refresh, fail }) {
  const [mode, set] = useState("login"),
    [demo, code] = useState(""),
    [busy, wait] = useState(false),
    [config, configure] = useState({ microsoftEnabled: false, passwordLogin: false, emailRegistration: false });
  useEffect(() => {
    api.get("/auth/microsoft/config").then(r => configure(r.data)).catch(fail);
    const params = new URLSearchParams(window.location.search);
    const reason = params.get("sso_error");
    if (reason) {
      const messages = { configuration: "Microsoft login is not configured yet.", state: "Your sign-in session expired. Please retry.", cancelled: "Microsoft sign-in was cancelled.", authentication: "Microsoft could not verify this sign-in. Please retry.", not_authorized: "Your Microsoft account is not authorized in the university directory. Contact the hostel administrator." };
      fail(messages[reason] || "Microsoft sign-in failed.");
      window.history.replaceState({}, "", window.location.pathname);
    }
  }, []);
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
          {mode === "login" && (
            <>
              <a className={"button microsoft-login" + (!config.microsoftEnabled ? " disabled" : "")}
                 href={config.microsoftEnabled ? "/api/auth/microsoft/start" : undefined}
                 aria-disabled={!config.microsoftEnabled}
                 onClick={e => { if (!config.microsoftEnabled) e.preventDefault(); }}>
                <span className="ms-grid" aria-hidden="true"><i/><i/><i/><i/></span>
                Sign in with Microsoft
              </a>
              {!config.microsoftEnabled && <small>Microsoft sign-in requires a university Entra app registration.</small>}
              {config.passwordLogin && <p className="login-divider">Or use a development account</p>}
            </>
          )}
          {(mode !== "login" || config.passwordLogin) && <>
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
          {mode === "login" && config.emailRegistration && <button
            type="button"
            className="plain"
            onClick={() => set("register")}>New student? Register here</button>}
          {mode !== "login" && <button
            type="button"
            className="plain"
            onClick={() => set("login")}
          >
            Back to sign in
          </button>}
          </>}
        </form>
      </section>
    </main>
  );
}
