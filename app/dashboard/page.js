'use client';
import './dashboard.css';
import { useEffect, useState } from 'react';
import { ensureStore, saveStore, apiCall } from '../../lib/store.js';
import { getRole } from '../../lib/roles.js';
import { initReveals } from '../../lib/reveal.js';

const rs = (n) => 'Rs ' + Number(n || 0).toLocaleString('en-US');
const digits = (p) => String(p || '').replace(/\D/g, '');
const NEXT = { new: 'packed', confirmed: 'packed', packed: 'delivered' };
const NEXTLABEL = { new: 'Pack order', confirmed: 'Pack order', packed: 'Mark delivered' };
const COLS = [
  { key: 'new', label: 'New', color: '#1E7A46', match: (s) => s === 'new' || s === 'confirmed' },
  { key: 'clarify', label: 'Needs clarification', color: '#E8930C', match: (s) => s === 'needs_clarification' || s === 'pending_owner' },
  { key: 'packed', label: 'Packed', color: '#7C5C10', match: (s) => s === 'packed' },
  { key: 'delivered', label: 'Delivered', color: '#4C6444', match: (s) => s === 'delivered' },
];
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

  useEffect(() => { setRole(getRole()); }, []);

  useEffect(() => {
    (async () => {
      const s = await ensureStore();
      setStore(s);
      try {
        const r = await apiCall({ action: 'summary', store: s });
        if (r && r.store) setStore(r.store);
        if (r && r.result) setSummary(r.result);
        else if (r && r.summary) setSummary(r.summary);
      } catch (e) { /* summary is best-effort */ }
    })();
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
        <div className="stat rv"><div><label>Sales today</label><b>{summary ? rs(summary.revenue) : '...'}</b><small>Cash and credit combined</small></div></div>
        <div className="stat rv"><div><label>Orders today</label><b>{summary ? summary.orders : '...'}</b><small>Confirmed orders so far</small></div></div>
        <div className="stat rv"><div><label>Credit outstanding</label><b>{summary ? rs(summary.credit_outstanding) : '...'}</b><small>Across all customer accounts</small></div></div>
        <div className="stat rv"><div><label>Open owner items</label><b>{openQueue.length}</b><small>{lowItems.length} low-stock alert{lowItems.length === 1 ? '' : 's'}</small></div></div>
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
          {WA_LEGEND.map(([cls, label, text]) => (
            <div className="feed-item" key={cls}>
              <div>
                <h4>{label}</h4>
                <p>{text}</p>
                <span className={'wchip ' + cls}>{label}</span>
              </div>
            </div>
          ))}
          <p style={{ fontWeight: 700, marginTop: 14 }}>No WhatsApp messages yet today.</p>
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
