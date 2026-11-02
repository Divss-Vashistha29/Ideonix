import { useState } from "react";
import { Languages, MessageSquareText, Search, Sparkles, Target } from "lucide-react";
import { login, signup } from "./api";

const STEPS = [
  { icon: Sparkles, title: "Understand", text: "Reads your idea" },
  { icon: Search, title: "Find rivals", text: "Searches Google Play" },
  { icon: MessageSquareText, title: "Read reviews", text: "Spots the gaps" },
  { icon: Target, title: "Score it", text: "Build, Pivot or Avoid" },
];

export default function AuthScreen({ onDone }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (key) => (event) => setForm({ ...form, [key]: event.target.value });
  const isSignup = mode === "signup";

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = isSignup
        ? await signup(form.name, form.email, form.password)
        : await login(form.email, form.password);
      localStorage.setItem("token", res.access_token);
      onDone();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-split">
      <aside className="auth-hero">
        <div className="auth-brand">
          <img src="/ideonix_logo.jpeg" alt="" />
          <strong>IDEONIX</strong>
        </div>

        <h1>
          Turn an app idea into <span>evidence</span> before a single line of code is written.
        </h1>
        <p className="auth-lead">
          Type your idea in English, Hindi or Hinglish. Ideonix finds the competing apps on Google Play,
          reads their user reviews and shows you the gaps worth building for.
        </p>

        <div className="hero-stage" aria-hidden="true">
          <div className="hero-card hc-input">
            <small>You type</small>
            <b>kharch ka hisaab rakhne wala app</b>
            <span><Languages size={14} /> Understood: expense tracker</span>
          </div>
          <div className="hero-card hc-score">
            <small>Example report</small>
            <div className="hc-score-row"><strong>82</strong><em>/100</em><i className="hc-stamp">Build</i></div>
            <div className="hc-bar"><i /></div>
          </div>
          <div className="hero-card hc-gap">
            <small>Top complaint found</small>
            <b>Too many ads</b>
            <div className="hc-bar warm"><i /></div>
          </div>
        </div>

        <ol className="hero-steps">
          {STEPS.map((s, i) => {
            const Icon = s.icon;
            return (
              <li key={s.title} style={{ "--i": i }}>
                <span className="hs-icon"><Icon size={18} /></span>
                <strong>{s.title}</strong>
                <small>{s.text}</small>
              </li>
            );
          })}
        </ol>

        <div className="hero-usp">
          <span>Evidence first</span>
          <span>Hinglish first</span>
          <span>Transparent scoring</span>
          <span>Honest reports</span>
        </div>
      </aside>

      <div className="panel auth-card">
        <h2>{isSignup ? "Create your account" : "Welcome back"}</h2>
        <p className="auth-sub">
          {isSignup ? "Start validating ideas with real market data." : "Log in to continue to your workspace."}
        </p>
        <form onSubmit={submit}>
          {isSignup && (
            <>
              <label htmlFor="auth-name">Name</label>
              <input id="auth-name" value={form.name} onChange={set("name")} required />
            </>
          )}
          <label htmlFor="auth-email">Email</label>
          <input id="auth-email" type="email" value={form.email} onChange={set("email")} required />
          <label htmlFor="auth-pass">Password</label>
          <input
            id="auth-pass"
            type="password"
            minLength={8}
            value={form.password}
            onChange={set("password")}
            placeholder="8 or more characters"
            required
          />
          {error && <p style={{ color: "#c2410c" }}>{error}</p>}
          <button type="submit" className="primary-button" disabled={busy}>
            {busy ? "Please wait..." : isSignup ? "Sign up" : "Log in"}
          </button>
        </form>
        <p className="auth-switch" onClick={() => setMode(isSignup ? "login" : "signup")}>
          {isSignup ? "Already have an account? Log in" : "New here? Create an account"}
        </p>
      </div>
    </div>
  );
}
