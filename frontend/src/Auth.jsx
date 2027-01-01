import { useState } from "react";
import { api, login } from "./api";

export default function Auth({ onDone }) {
  const [isNew, setNew] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError("");
    const f = Object.fromEntries(new FormData(e.target));
    try {
      if (isNew) await api("auth/register/", "POST", f, false);
      await login(f.username, f.password); onDone();
    } catch (err) { setError(err.message); }
    setBusy(false);
  }
  return (
    <div className="auth">
      <section>
        <div className="brand">HookRelay</div>
        <h1>Every webhook, followed to its destination.</h1>
        <p>Signed delivery, automatic retries and a record of each attempt.</p>
        <div className="track demo" aria-hidden="true"><i className="bad">503</i><i className="bad">503</i><i className="good">200</i></div>
      </section>
      <form onSubmit={submit}>
        <h2>{isNew ? "Create your account" : "Sign in"}</h2>
        {error && <div className="alert alert-danger" role="alert">{error}</div>}
        <label>Username<input name="username" className="form-control" required autoComplete="username" /></label>
        {isNew && <label>Email<input name="email" type="email" className="form-control" autoComplete="email" /></label>}
        <label>Password<input name="password" type="password" className="form-control" required minLength={isNew ? 8 : 1} autoComplete={isNew ? "new-password" : "current-password"} /></label>
        <button className="btn btn-primary w-100" disabled={busy}>{busy ? "Please wait…" : isNew ? "Create account" : "Sign in"}</button>
        <button type="button" className="btn btn-link w-100" onClick={() => { setNew(!isNew); setError(""); }}>
          {isNew ? "I already have an account" : "Create an account"}</button>
      </form>
    </div>
  );
}
