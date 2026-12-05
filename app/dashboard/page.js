'use client';
import './dashboard.css';
import { useEffect, useRef, useState } from 'react';
import { ensureStore, saveStore, apiCall } from '../../lib/store.js';
import { getRole } from '../../lib/roles.js';
import { initReveals } from '../../lib/reveal.js';

const rs = (n) => 'Rs ' + Number(n || 0).toLocaleString('en-US');

// Animated number: eases from its previous value to the target with the
// site's motion feel; reduced-motion users get the final value at once.
function useCountUp(target, dur = 900) {
  const [val, setVal] = useState(null);
  const fromRef = useRef(0);
  useEffect(() => {
    if (target === null || target === undefined) { setVal(null); return; }
    const to = Number(target) || 0;
    if (typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      fromRef.current = to; setVal(to); return;
    }
    const from = fromRef.current;
    if (from === to) { setVal(to); return; }
    let raf; const t0 = performance.now();
    const tick = (t) => {
      const p = Math.min(1, (t - t0) / dur);
      const e = 1 - Math.pow(1 - p, 4);
      const v = Math.round(from + (to - from) * e);
      setVal(v);
      if (p < 1) raf = requestAnimationFrame(tick); else fromRef.current = to;
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, dur]);
  return val;
}
const digits = (p) => String(p || '').replace(/\D/g, '');
const NEXT = { new: 'packed', confirmed: 'packed', packed: 'delivered' };
const NEXTLABEL = { new: 'Pack order', confirmed: 'Pack order', packed: 'Mark delivered' };
const COLS = [
  { key: 'new', label: 'New', color: '#1E7A46', match: (s) => s === 'new' || s === 'confirmed' },
  { key: 'clarify', label: 'Needs clarification', color: '#E8930C', match: (s) => s === 'needs_clarification' || s === 'pending_owner' },
  { key: 'packed', label: 'Packed', color: '#7C5C10', match: (s) => s === 'packed' },
  { key: 'delivered', label: 'Delivered', color: '#4C6444', match: (s) => s === 'delivered' },
];
const WA_CLS = { 'Accepted': 'acc', 'Rejected': 'rej', 'Needs reply': 'rep', 'Owner decision': 'own' };
const WA_LEGEND = [
  ['acc', 'Accepted', 'The order passed every check and is confirmed.'],
  ['rej', 'Rejected', 'The message could not become an order, and the reason is recorded.'],
  ['rep', 'Needs reply', 'The customer was asked one clear question and we are waiting for the answer.'],
  ['own', 'Owner decision', 'This one needs you. Approve, correct, or reject it from the queue.'],
];

export default function DashboardPage() {
  const [store, setStore] = useState(null);
  const [summary, setSummary] = useState(null);
  const [corrSku, setCorrSku] = useState({});
  const [corrTerm, setCorrTerm] = useState({});
  const [busy, setBusy] = useState('');
  const [role, setRole] = useState('owner');
  const isOwner = role === 'owner';
  const animRevenue = useCountUp(summary ? summary.revenue : null);
  const animOrders = useCountUp(summary ? summary.orders : null);
  const animCredit = useCountUp(summary ? summary.credit_outstanding : null);
  const [waEvents, setWaEvents] = useState(null);
  const [chartsOn, setChartsOn] = useState(false);
  useEffect(() => { const r = requestAnimationFrame(() => setChartsOn(true)); return () => cancelAnimationFrame(r); }, []);

  useEffect(() => { setRole(getRole()); }, []);

  useEffect(() => {
    (async () => {
      const s = await ensureStore();
      setStore(s);
      try {
        const r = await apiCall({ action: 'summary', store: s });
        if (r && r.store) setStore(r.store);
        if (r && r.summary) setSummary(r.summary);
        else if (r && r.result) setSummary(r.result);
      } catch (e) { /* summary is best-effort */ }
    })();
  }, []);

  // WhatsApp live feed: real rows from Supabase whatsapp_events (written
  // by the webhook project), newest first. Best-effort: any failure or a
  // missing public env var leaves the honest empty state in place.
  useEffect(() => {
    const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
    const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
    if (!url || !key) { setWaEvents([]); return; }
    let stop = false;
    const load = async () => {
      try {
        const r = await fetch(url.replace(/\/$/, '') + '/rest/v1/whatsapp_events?select=*&order=created_at.desc&limit=10',
          { headers: { apikey: key, Authorization: 'Bearer ' + key } });
        if (!r.ok) return;
        const rows = await r.json();
        if (!stop && Array.isArray(rows)) setWaEvents(rows);
      } catch (e) { /* feed is best-effort */ }
    };
    load();
    const t = setInterval(load, 30000);
    return () => { stop = true; clearInterval(t); };
  }, []);

  useEffect(() => { if (store) initReveals(); }, [store, summary]);

  if (!store) return <main><p style={{ padding: '120px 24px', textAlign: 'center', fontWeight: 700 }}>Loading the shop...</p></main>;

  const custName = (phone) => {
    const c = store.customers[digits(phone)] || store.customers[phone];
    return c ? c.name : (phone || 'Unknown number');
  };
  const orderById = (id) => (store.orders || []).find((o) => o.id === id);
  const threshold = (store.rules && store.rules.low_stock_threshold) || 5;
  const lowItems = Object.entries(store.catalog || {})
    .filter(([, it]) => it.stock <= threshold || it.stock === 0)
    .sort((a, b) => a[1].stock - b[1].stock);
  const openQueue = (store.owner_queue || []).filter((q) => q.status === 'open');

  // ---- Sales overview charts: every number below comes from the live
  // store the page already loaded. Nothing is hardcoded; empty data
  // renders an honest empty state instead of bars.
  const allOrders = store.orders || [];
  const revOrders = allOrders.filter((o) => Number(o.total) > 0).slice().sort((a, b) => (a.ts || 0) - (b.ts || 0));
  const maxRev = revOrders.reduce((m, o) => Math.max(m, Number(o.total) || 0), 0) || 1;
  const statusSegs = COLS.map((c) => ({ label: c.label, color: c.color, count: allOrders.filter((o) => c.match(o.status)).length }))
    .concat([{ label: 'Owner decision', color: '#B3261E', count: openQueue.length }])
    .filter((s) => s.count > 0);
  const statusTotal = statusSegs.reduce((a, s) => a + s.count, 0);
  const itemMap = {};
  allOrders.forEach((o) => (o.lines || []).forEach((l) => {
    const k = l.sku || l.name || 'Item';
    if (!itemMap[k]) itemMap[k] = { name: l.name || l.sku, qty: 0, unit: l.unit || '' };
    itemMap[k].qty += Number(l.qty) || 0;
  }));
  const topItems = Object.values(itemMap).sort((a, b) => b.qty - a.qty).slice(0, 5);
  const maxQty = topItems.reduce((m, i) => Math.max(m, i.qty), 0) || 1;

  const move = (order) => {
    const next = NEXT[order.status];
    if (!next) return;
    const s2 = { ...store, orders: store.orders.map((o) => (o.id === order.id ? { ...o, status: next } : o)) };
    saveStore(s2); setStore(s2);
  };

  const resolve = async (q, approve) => {
    setBusy(q.id);
    const r = await apiCall({ action: 'owner_resolve', store, queue_id: q.id, approve });
    if (r && r.store) setStore(r.store);
    setBusy('');
  };

  const teach = async (q) => {
    const sku = corrSku[q.id];
    const term = (corrTerm[q.id] || '').trim();
    if (!sku || !term) return;
    setBusy(q.id + 'c');
    const r = await apiCall({ action: 'correction', store, raw_term: term, sku });
    if (r && r.store) setStore(r.store);
    setBusy('');
  };

  const lineSummary = (o) => (o.lines || []).map((l) => `${l.qty} ${l.unit} ${l.name || l.sku}`).join(' · ');

  return (
    <main>
      <div className="pagehead">
        <div>
          <h2><span className="rv">Owner Dashboard</span></h2>
          <p><span className="rv">Live orders, stock, and decisions for Apna Kiryana.</span></p>
        </div>
        <div className="sp"></div>
        <span className="livechip rv"><i></i>Live</span>
      </div>

      <section className="stats">
        <div className="stat rv"><div><label>Sales today</label><b>{animRevenue === null ? '...' : rs(animRevenue)}</b><small>Cash and credit combined</small></div></div>
        <div className="stat rv"><div><label>Orders today</label><b>{animOrders === null ? '...' : animOrders}</b><small>Confirmed orders so far</small></div></div>
        <div className="stat rv"><div><label>Credit outstanding</label><b>{animCredit === null ? '...' : rs(animCredit)}</b><small>Across all customer accounts</small></div></div>
        <div className="stat rv"><div><label>Open owner items</label><b>{openQueue.length}</b><small>{lowItems.length} low-stock alert{lowItems.length === 1 ? '' : 's'}</small></div></div>
      </section>

      <section className="charts band">
        <div className="cardhead rv"><h3>Sales overview</h3><div className="sp"></div><span className="livechip"><i></i>From live orders</span></div>
        <div className="charts-grid">
          <div className="chartbox rv">
            <h4>Revenue per order</h4>
            {revOrders.length === 0
              ? <p className="chartempty">No sales yet today.</p>
              : (
                <div className="bars" role="img" aria-label="Bar chart of revenue per order">
                  {revOrders.map((o, i) => (
                    <div className="bar" key={o.id}>
                      <span className="bval">{rs(o.total)}</span>
                      <div className="btrack"><i style={{ height: (chartsOn ? Math.max(4, Math.round((Number(o.total) / maxRev) * 100)) : 0) + '%', transitionDelay: (i * 60) + 'ms' }}></i></div>
                      <span className="blab">{String(o.id).replace('ORD-', '#')}</span>
                    </div>
                  ))}
                </div>
              )}
          </div>
          <div className="chartbox rv">
            <h4>Orders by status</h4>
            {statusTotal === 0
              ? <p className="chartempty">No orders yet today.</p>
              : (
                <>
                  <div className="stack" role="img" aria-label="Orders by status">
                    {statusSegs.map((s, i) => (
                      <i key={s.label} style={{ width: (chartsOn ? (s.count / statusTotal) * 100 : 0) + '%', background: s.color, transitionDelay: (i * 60) + 'ms' }}></i>
                    ))}
                  </div>
                  <div className="slegend">
                    {statusSegs.map((s) => (
                      <span key={s.label}><i style={{ background: s.color }}></i>{s.label}<b>{s.count}</b></span>
                    ))}
                  </div>
                </>
              )}
          </div>
          <div className="chartbox rv">
            <h4>Top items sold</h4>
            {topItems.length === 0
              ? <p className="chartempty">No items sold yet today.</p>
              : topItems.map((it, i) => (
                <div className="titem" key={it.name}>
                  <div className="trow"><span className="tnm">{it.name}</span><span className="tqty">{it.qty} {it.unit}</span></div>
                  <div className="tmeter"><i style={{ width: (chartsOn ? Math.round((it.qty / maxQty) * 100) : 0) + '%', transitionDelay: (i * 60) + 'ms' }}></i></div>
                </div>
              ))}
          </div>
        </div>
      </section>

      <section className="midgrid band">
        <div className="decision rv">
          <div className="cardhead">
            <h3>Needs your decision</h3>
            <span className="count">{openQueue.length}</span>
          </div>
          {openQueue.length === 0 && <p style={{ fontWeight: 600 }}>Nothing is waiting. The shop is running itself.</p>}
          {openQueue.map((q) => {
            const ord = q.order_id ? orderById(q.order_id) : null;
            return (
              <div className="dec-item" key={q.id}>
                <div className="dec-av">?</div>
                <div>
                  <h4>{q.type.replace(/_/g, ' ')} · {custName(q.phone)}</h4>
                  <p>{q.detail}</p>
                  {ord && <p><b>{ord.id} · {rs(ord.total)}</b></p>}
                  <span className="riskchip">{q.type.replace(/_/g, ' ')}</span>
                  {isOwner ? (
                  <div style={{ display: 'flex', gap: 8, marginTop: 10, flexWrap: 'wrap' }}>
                    <input type="text" placeholder="Word the customer used" value={corrTerm[q.id] || ''}
                      onChange={(e) => setCorrTerm({ ...corrTerm, [q.id]: e.target.value })}
                      style={{ minHeight: 44, padding: '0 10px', borderRadius: 10, border: '1.5px solid var(--line, #E3D9BE)' }} />
                    <select value={corrSku[q.id] || ''} onChange={(e) => setCorrSku({ ...corrSku, [q.id]: e.target.value })}
                      style={{ minHeight: 44, borderRadius: 10, padding: '0 8px' }}>
                      <option value="">Teach a product...</option>
                      {Object.entries(store.catalog).map(([sku, it]) => <option key={sku} value={sku}>{it.name}</option>)}
                    </select>
                    <button className="btn btn-approve" style={{ background: '#fff', color: 'var(--g800, #0E4527)', border: '1.5px solid var(--line, #E3D9BE)' }}
                      disabled={busy === q.id + 'c'} onClick={() => teach(q)}>Correct</button>
                  </div>
                  ) : (
                    <p style={{ marginTop: 10, fontWeight: 700, fontSize: 13 }}>Owner only. Staff can watch this queue, but approving, correcting, and rejecting stay with the owner.</p>
                  )}
                </div>
                {isOwner && (
                <div className="dec-btns">
                  <button className="btn btn-approve" disabled={busy === q.id} onClick={() => resolve(q, true)}>Approve</button>
                  <button className="btn btn-reject" disabled={busy === q.id} onClick={() => resolve(q, false)}>Reject</button>
                </div>
                )}
              </div>
            );
          })}
        </div>

        <div className="stock rv">
          <div className="cardhead"><h3>Stock and low-stock alerts</h3></div>
          {lowItems.length === 0 && <p style={{ fontWeight: 600 }}>Every shelf is above the low-stock line.</p>}
          {lowItems.map(([sku, it]) => (
            <div className="stock-row" key={sku}>
              <span className={'sdot ' + (it.stock === 0 ? 'r' : 'a')}></span>
              <span className="snm">{it.name}<small>{sku}</small></span>
              <span className={'sqty' + (it.stock === 0 ? ' bad' : '')}>{it.stock} {it.unit}{it.stock === 1 ? '' : 's'}</span>
              {it.stock === 0
                ? <span className="badge oos">Out of stock</span>
                : <span className="badge low">Running low</span>}
            </div>
          ))}
        </div>
      </section>

      <section className="board band rv">
        <div className="cardhead"><h3>Orders Board</h3><div className="sp"></div><span className="livechip"><i></i>Live</span></div>
        <div className="cols">
          {COLS.map((col) => {
            const items = (store.orders || []).filter((o) => col.match(o.status));
            return (
              <div className="col" key={col.key}>
                <div className="colhead"><i style={{ background: col.color }}></i><b>{col.label}</b><span>{items.length}</span></div>
                {items.map((o) => (
                  <div className="ocard" key={o.id}>
                    <div className="r1"><b>{o.id}</b><span>{o.status}</span></div>
                    <h5>{custName(o.phone)}</h5>
                    <p>{lineSummary(o)} · {rs(o.total)}</p>
                    {o.version > 1 && <span className="tag v2">Invoice v{o.version} · changed lines marked</span>}
                    {(o.flags || []).map((f, i) => <span className="tag warn" key={i}>{typeof f === 'string' ? f : (f.flag || '')}</span>)}
                    {NEXT[o.status] && (
                      <button className="btn btn-approve" style={{ marginTop: 10, minHeight: 44 }} onClick={() => move(o)}>{NEXTLABEL[o.status]}</button>
                    )}
                  </div>
                ))}
                {items.length === 0 && <p style={{ fontSize: 13, fontWeight: 600, opacity: .7 }}>No orders here yet.</p>}
              </div>
            );
          })}
        </div>
      </section>

      <section className="botgrid band">
        <div className="feed rv">
          <div className="cardhead"><h3>WhatsApp live feed</h3><div className="sp"></div><span className="livechip"><i></i>Via webhook project</span></div>
          {waEvents && waEvents.length > 0 && waEvents.map((ev) => {
            const nm = (ev.flags || []).find((f) => f && f.flag === 'sender_name');
            const when = ev.created_at ? new Date(ev.created_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }) : '';
            return (
              <div className="feed-item" key={ev.id || ev.wa_message_id}>
                <div>
                  <h4>{(nm && nm.detail) || ev.phone || 'WhatsApp'}</h4>
                  <p>{ev.body || ''}</p>
                  <span className={'wchip ' + (WA_CLS[ev.display_status] || 'own')}>{ev.display_status || 'Owner decision'}</span>
                </div>
                <span className="tm">{when}</span>
              </div>
            );
          })}
          {WA_LEGEND.map(([cls, label, text]) => (
            <div className="feed-item" key={cls}>
              <div>
                <h4>{label}</h4>
                <p>{text}</p>
                <span className={'wchip ' + cls}>{label}</span>
              </div>
            </div>
          ))}
          {waEvents && waEvents.length === 0 && <p style={{ fontWeight: 700, marginTop: 14 }}>No WhatsApp messages yet today.</p>}
        </div>
        <div className="trace rv">
          <div className="cardhead"><h3>How this message was handled</h3></div>
          <p style={{ fontWeight: 600 }}>Every step, the extracted order, the checks, and the flags, in order.</p>
          <a href="/trace" className="btn btn-approve" style={{ display: 'inline-flex', alignItems: 'center', minHeight: 44, marginTop: 12, textDecoration: 'none' }}>Open the Trace page</a>
        </div>
      </section>
    </main>
  );
}
