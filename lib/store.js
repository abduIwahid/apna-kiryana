// Client store helper for Apna Kiryana.
// The Python engine is stateless per call: the whole store travels
// with every request and the returned store is saved locally.
const KEY = 'ak-store';
const TKEY = 'ak-traces';

export function loadLocalStore() {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? JSON.parse(raw) : null;
  } catch { return null; }
}

export function saveStore(s) {
  try { if (s) localStorage.setItem(KEY, JSON.stringify(s)); } catch {}
}

export async function apiCall(payload) {
  // Least privilege: the browser always sends its session role, and a
  // missing one means a guest, which is a customer — never the owner.
  // (The API treats a truly absent role as a trusted CLI/test call;
  // the browser never omits it.)
  let role = 'customer';
  try {
    const raw = localStorage.getItem('ak-session');
    if (raw) {
      try { const s = JSON.parse(raw); if (s && s.role) role = s.role; } catch {}
    }
  } catch {}
  const res = await fetch('/api/run.py', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...(payload || {}), role: (payload && payload.role) || role }),
  });
  const data = await res.json();
  if (data && data.store) saveStore(data.store);
  return data;
}

export async function ensureStore() {
  const local = loadLocalStore();
  if (local) return local;
  const data = await apiCall({ action: 'reset', store: null });
  return data.store || loadLocalStore();
}

export function recordTrace(entry) {
  try {
    const list = loadTraces();
    list.unshift(entry);
    localStorage.setItem(TKEY, JSON.stringify(list.slice(0, 50)));
  } catch {}
}

export function loadTraces() {
  try {
    const raw = localStorage.getItem(TKEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch { return []; }
}

export function recordTraceFromResult(result, meta) {
  if (result && result.trace) {
    recordTrace({ ts: Date.now(), ...(meta || {}), kind: result.kind, trace: result.trace });
  }
}
