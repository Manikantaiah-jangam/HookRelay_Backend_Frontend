import { useCallback, useEffect, useState } from "react";
import { api, loggedIn, logout } from "./api";
import Auth from "./Auth.jsx";
import { Overview, Endpoints, Events } from "./pages.jsx";

const TABS = { Overview, Endpoints, Events };

export default function App() {
  const [authed, setAuthed] = useState(loggedIn());
  useEffect(() => {
    const out = () => setAuthed(false);
    window.addEventListener("logout", out);
    return () => window.removeEventListener("logout", out);
  }, []);
  return authed ? <Shell /> : <Auth onDone={() => setAuthed(true)} />;
}

function Shell() {
  const [tab, setTab] = useState("Overview");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const load = useCallback(async () => {
    try {
      const [endpoints, events, attempts] = await Promise.all(
        ["endpoints/", "events/", "deliveries/attempts/"].map((p) => api(p)));
      setData({ endpoints, events, attempts }); setError("");
    } catch (e) { setError(e.message); }
  }, []);
  useEffect(() => { load(); const t = setInterval(load, 5000); return () => clearInterval(t); }, [load]);
  const Page = TABS[tab];
  return (
    <div className="shell">
      <aside>
        <div className="brand">HookRelay</div>
        <nav>{Object.keys(TABS).map((t) =>
          <button key={t} className={t === tab ? "on" : ""} aria-current={t === tab ? "page" : undefined} onClick={() => setTab(t)}>{t}</button>)}</nav>
        <button className="out" onClick={logout}>Sign out</button>
      </aside>
      <main>
        {error && <div className="alert alert-danger" role="alert">{error}</div>}
        {data ? <Page {...data} reload={load} go={setTab} /> : !error && <div className="spinner-border text-primary" aria-label="Loading" />}
      </main>
    </div>
  );
}
