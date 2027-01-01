import { useState } from "react";
import { api } from "./api";

const when = (d) => new Date(d).toLocaleString();
const Status = ({ s }) => <span className={`pill ${s}`}>{s}</span>;
const Empty = ({ children }) => <div className="empty">{children}</div>;
const Head = ({ title, children }) => <header><h1>{title}</h1>{children}</header>;

function Modal({ title, onClose, children }) {
  return (
    <div className="veil" onKeyDown={(e) => e.key === "Escape" && onClose()}>
      <div className="sheet" role="dialog" aria-modal="true" aria-label={title}>
        <div className="d-flex justify-content-between mb-3"><h2>{title}</h2><button className="btn-close" aria-label="Close" onClick={onClose} autoFocus /></div>
        {children}
      </div>
    </div>
  );
}

function Form({ action, label, done, children }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError("");
    try { await action(Object.fromEntries(new FormData(e.target))); done(); }
    catch (err) { setError(err.message); setBusy(false); }
  }
  return (
    <form onSubmit={submit}>
      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {children}
      <button className="btn btn-primary" disabled={busy}>{label}</button>
    </form>
  );
}

function EventList({ events, endpoints, attempts }) {
  const [openId, setOpen] = useState(null);
  const open = events.find((e) => e.id === openId);
  const name = (id) => endpoints.find((x) => x.id === id)?.name;
  const tries = (id) => attempts.filter((a) => a.event === id).sort((a, b) => a.attempt_number - b.attempt_number);
  return (
    <>
      <div className="list">{events.map((e) =>
        <button key={e.id} className="row-item" onClick={() => setOpen(e.id)}>
          <div><strong>{e.event_type}</strong><small>{name(e.endpoint)}, {when(e.created_at)}</small></div>
          <div className="track">{tries(e.id).map((a) => <i key={a.id} className={a.success ? "good" : "bad"}>{a.response_status ?? "ERR"}</i>)}</div>
          <Status s={e.status} />
        </button>)}
      </div>
      {open && <Modal title={`${open.event_type} #${open.id}`} onClose={() => setOpen(null)}>
        <p><Status s={open.status} /> to {name(open.endpoint)}</p>
        {open.status === "pending" && <p>Next attempt due {when(open.next_retry_at)}.</p>}
        <h3>Payload</h3><pre>{JSON.stringify(open.payload, null, 2)}</pre>
        <h3>Attempts</h3>
        {!tries(open.id).length && <p>No attempts yet. Make sure the delivery worker is running.</p>}
        {tries(open.id).map((a) => <div key={a.id} className="mb-2">
          <strong>Attempt {a.attempt_number}: {a.response_status ?? "no response"}</strong><small className="d-block">{when(a.attempted_at)}</small>
          {a.response_body && <pre>{a.response_body}</pre>}
        </div>)}
      </Modal>}
    </>
  );
}

export function Overview(props) {
  const { events, endpoints, go } = props;
  const count = (s) => events.filter((e) => e.status === s).length;
  return (
    <>
      <Head title="Overview" />
      <div className="stats">{["delivered", "pending", "processing", "failed"].map((s) =>
        <div key={s} className={s}><b>{count(s)}</b><span className="text-capitalize">{s}</span></div>)}</div>
      <h2 className="mb-3">Recent events</h2>
      {events.length ? <EventList {...props} events={events.slice(0, 6)} />
        : <Empty><p>No events yet.</p><button className="btn btn-primary" onClick={() => go(endpoints.length ? "Events" : "Endpoints")}>
          {endpoints.length ? "Send your first event" : "Add your first endpoint"}</button></Empty>}
    </>
  );
}

export function Endpoints({ endpoints, reload }) {
  const [edit, setEdit] = useState(null);
  const [error, setError] = useState("");
  const run = (p) => p.then(reload).catch((e) => setError(e.message));
  const done = () => { setEdit(null); reload(); };
  const save = (f) => {
    const body = { ...f, is_active: !!f.is_active };
    if (!body.secret) delete body.secret;
    return edit.id ? api(`endpoints/${edit.id}/`, "PATCH", body) : api("endpoints/", "POST", body);
  };
  const generate = (e) => {
    e.target.form.secret.value = Array.from(crypto.getRandomValues(new Uint8Array(24)), (b) => b.toString(16).padStart(2, "0")).join("");
    e.target.form.secret.type = "text";
  };
  return (
    <>
      <Head title="Endpoints"><button className="btn btn-primary" onClick={() => setEdit({ is_active: true })}>Add endpoint</button></Head>
      {error && <div className="alert alert-danger">{error}</div>}
      {!endpoints.length && <Empty>Add the URL that should receive your webhooks.</Empty>}
      <div className="list">{endpoints.map((p) =>
        <div key={p.id} className="row-item">
          <div><strong>{p.name}</strong><small>{p.url}</small></div>
          <div className="form-check form-switch"><input className="form-check-input" type="checkbox" role="switch" aria-label={`${p.name} active`} checked={p.is_active}
            onChange={() => run(api(`endpoints/${p.id}/`, "PATCH", { is_active: !p.is_active }))} /></div>
          <div className="text-nowrap">
            <button className="btn btn-sm btn-outline-primary me-2" onClick={() => setEdit(p)}>Edit</button>
            <button className="btn btn-sm btn-outline-danger" onClick={() => window.confirm(`Delete ${p.name}? Its events and history are deleted too.`) && run(api(`endpoints/${p.id}/`, "DELETE"))}>Delete</button>
          </div>
        </div>)}
      </div>
      {edit && <Modal title={edit.id ? "Edit endpoint" : "Add endpoint"} onClose={() => setEdit(null)}>
        <Form action={save} label="Save endpoint" done={done}>
          <label>Name<input name="name" className="form-control" defaultValue={edit.name} required maxLength={120} /></label>
          <label>URL<input name="url" type="url" className="form-control" defaultValue={edit.url} required /></label>
          <label>Signing secret<input name="secret" type="password" className="form-control" required={!edit.id} placeholder={edit.id ? "Leave blank to keep the current secret" : ""} /></label>
          <button type="button" className="btn btn-link p-0 mb-3" onClick={generate}>Generate a secret (copy it before saving)</button>
          <label className="form-check"><input type="checkbox" name="is_active" className="form-check-input" defaultChecked={edit.is_active} />Active</label>
        </Form>
      </Modal>}
    </>
  );
}

export function Events(props) {
  const { events, endpoints, reload } = props;
  const [adding, setAdding] = useState(false);
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const shown = events.filter((e) => (filter === "all" || e.status === filter) && e.event_type.toLowerCase().includes(query.toLowerCase()));
  const send = (f) => {
    let payload;
    try { payload = JSON.parse(f.payload); } catch { return Promise.reject(new Error("Payload isn’t valid JSON. Check quotes and commas.")); }
    return api("events/", "POST", { ...f, endpoint: Number(f.endpoint), payload });
  };
  return (
    <>
      <Head title="Events"><button className="btn btn-primary" disabled={!endpoints.length} onClick={() => setAdding(true)}>Send event</button></Head>
      <div className="d-flex gap-2 mb-3 flex-wrap">
        <input className="form-control w-auto" placeholder="Search by event type" aria-label="Search by event type" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select className="form-select w-auto" aria-label="Status" value={filter} onChange={(e) => setFilter(e.target.value)}>
          {["all", "pending", "processing", "delivered", "failed"].map((s) => <option key={s}>{s}</option>)}</select>
      </div>
      {shown.length ? <EventList {...props} events={shown} /> : <Empty>{events.length ? "No events match." : endpoints.length ? "Send an event to see it here." : "Add an endpoint first."}</Empty>}
      {adding && <Modal title="Send event" onClose={() => setAdding(false)}>
        <Form action={send} label="Send event" done={() => { setAdding(false); reload(); }}>
          <label>Endpoint<select name="endpoint" className="form-select">{endpoints.map((p) => <option key={p.id} value={p.id}>{p.name}{p.is_active ? "" : " (inactive)"}</option>)}</select></label>
          <label>Event type<input name="event_type" className="form-control" defaultValue="order.created" required /></label>
          <label>Payload (JSON)<textarea name="payload" className="form-control font-monospace" rows="5" defaultValue={'{\n  "order_id": 500\n}'} /></label>
          <label>Idempotency key<input name="idempotency_key" className="form-control" defaultValue={crypto.randomUUID()} required /></label>
        </Form>
      </Modal>}
    </>
  );
}
