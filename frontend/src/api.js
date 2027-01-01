const store = sessionStorage;
export const loggedIn = () => !!store.getItem("access");
export const logout = () => { store.clear(); window.dispatchEvent(new Event("logout")); };

const send = (path, method, body, token) => fetch(`/api/${path}`, {
  method,
  headers: { "Content-Type": "application/json", ...(token && { Authorization: `Bearer ${token}` }) },
  body: body && JSON.stringify(body),
});

export async function api(path, method = "GET", body, auth = true) {
  let res = await send(path, method, body, auth && store.getItem("access"));
  if (res.status === 401 && auth) {
    const r = await send("token/refresh/", "POST", { refresh: store.getItem("refresh") });
    if (!r.ok) { logout(); throw new Error("Your session ended. Sign in again."); }
    store.setItem("access", (await r.json()).access);
    res = await send(path, method, body, store.getItem("access"));
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const msg = data && Object.entries(data).map(([k, v]) =>
      `${["detail", "error", "non_field_errors"].includes(k) ? "" : k + ": "}${[v].flat().join(" ")}`).join(" ");
    throw new Error(msg || `Request failed (${res.status}). Check that the Django server is running.`);
  }
  return data;
}

export async function login(username, password) {
  const t = await api("token/", "POST", { username, password }, false);
  store.setItem("access", t.access); store.setItem("refresh", t.refresh);
}
