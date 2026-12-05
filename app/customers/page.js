'use client';
import './customers.css';
import { useEffect, useMemo, useState } from 'react';
import { ensureStore } from '../../lib/store.js';
import { initReveals } from '../../lib/reveal.js';

const rs = (n) => 'Rs ' + Number(n || 0).toLocaleString('en-US');
const digits = (p) => String(p || '').replace(/\D/g, '');
const initials = (n) => (n || '?').split(' ').map((w) => w[0]).slice(0, 2).join('');
const TYPES = ['all', 'household', 'dhaba', 'hotel', 'bakery', 'wholesale'];

export default function CustomersPage() {
  const [store, setStore] = useState(null);
  const [q, setQ] = useState('');
  const [type, setType] = useState('all');
  const [sel, setSel] = useState(null);

  useEffect(() => { (async () => setStore(await ensureStore()))(); }, []);
  useEffect(() => { if (store) initReveals(); }, [store]);

  const entries = useMemo(() => (store ? Object.entries(store.customers || {}) : []), [store]);

  if (!store) return <main><p style={{ padding: '120px 24px', textAlign: 'center', fontWeight: 700 }}>Loading customers...</p></main>;

  const cat = store.catalog || {};
  const nameOf = (sku) => (cat[sku] ? cat[sku].name : sku);
  const priceOf = (sku) => (cat[sku] ? cat[sku].price : 0);

  const shown = entries.filter(([key, c]) => {
    if (type !== 'all' && c.type !== type) return false;
    const needle = q.trim().toLowerCase();
    if (!needle) return true;
    return (c.name || '').toLowerCase().includes(needle)
      || digits(c.phone || key).includes(digits(needle) || needle)
      || (c.phone || '').toLowerCase().includes(needle);
  });

  const lineRows = (lines) => (lines || []).map((L, i) => (
    <div className="lr" key={i}><span>{L.qty} {L.unit} · {nameOf(L.sku)}</span><b>{rs(priceOf(L.sku) * L.qty)}</b></div>
  ));

  const selEntry = sel ? entries.find(([k]) => k === sel) : null;
  const selCust = selEntry ? selEntry[1] : null;
  const selOrders = selCust
    ? (store.orders || []).filter((o) => digits(o.phone) === digits(selEntry[0])).slice().reverse()
    : [];

  return (
    <main>
      <div className="phead rv">
        <h1>Customers</h1>
        <p>The shop remembers everyone: their usual items, their last order, and exactly where their credit stands.</p>
      </div>

      <div className="toolbar rv">
        <label className="search">
          <input type="text" placeholder="Search by name or phone number..." value={q} onChange={(e) => setQ(e.target.value)} />
        </label>
        <div className="chips">
          {TYPES.map((t) => (
            <button key={t} className={'chip' + (type === t ? ' on' : '')} onClick={() => setType(t)}>
              {t === 'all' ? 'All' : t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          ))}
        </div>
      </div>

      <div className="grid">
        {shown.map(([key, c]) => {
          const limit = c.credit_limit || 0;
          const bal = c.credit_balance || 0;
          const pct = limit ? Math.min(100, Math.round((bal / limit) * 1000) / 10) : 0;
          const over = limit > 0 && bal > limit;
          return (
            <article key={key} className={'cust rv' + (sel === key ? ' sel' : '')} onClick={() => setSel(sel === key ? null : key)}>
              <div className="top">
                <span className={'avatar' + (c.type !== 'household' ? ' biz' : '')}>{initials(c.name)}</span>
                <div><h3>{c.name}</h3><div className="ph">{c.phone || key}</div></div>
                <span className={'badge' + (c.type !== 'household' ? ' biz' : '')}>{c.type}</span>
              </div>
              <div className="credit">
                <div className="lab"><span>Credit used</span><b>{rs(bal)} of {rs(limit)}</b></div>
                <div className="meter"><i style={{ width: pct + '%' }} className={over ? 'hot' : undefined}></i></div>
              </div>
              <div className="usual">{(c.usual || []).map((s) => <span key={s}>{nameOf(s)}</span>)}</div>
            </article>
          );
        })}
      </div>
      <div className={'empty' + (shown.length === 0 ? ' show' : '')}>No customer matches that search yet.</div>

      {selCust && (
        <section className="profile rv in">
          <div>
            <div className="pf-head">
              <span className={'avatar' + (selCust.type !== 'household' ? ' biz' : '')}>{initials(selCust.name)}</span>
              <div><h2>{selCust.name}</h2><p>{selCust.phone || selEntry[0]} · {selCust.type.charAt(0).toUpperCase() + selCust.type.slice(1)}</p></div>
            </div>
            <div className="pf-block">
              <h4>Credit balance</h4>
              <div className="meter bigmeter"><i style={{ width: (selCust.credit_limit ? Math.min(100, (selCust.credit_balance / selCust.credit_limit) * 100) : 0) + '%' }} className={selCust.credit_balance > selCust.credit_limit ? 'hot' : undefined}></i></div>
              <div className="balrow"><b>{rs(selCust.credit_balance)}</b><span>of {rs(selCust.credit_limit)} limit</span></div>
            </div>
            <div className="pf-block">
              <h4>Usual items</h4>
              <div className="usual" style={{ marginTop: 0 }}>{(selCust.usual || []).map((s) => <span key={s}>{nameOf(s)}</span>)}</div>
            </div>
            {selCust.last_order && (
              <div className="pf-block">
                <h4>Last order · {selCust.last_order.days_ago} day{selCust.last_order.days_ago === 1 ? '' : 's'} ago</h4>
                <div className="lastlines">{lineRows(selCust.last_order.lines)}</div>
              </div>
            )}
          </div>
          <div>
            <div className="pf-block" style={{ marginTop: 0 }}>
              <h4>Order history</h4>
              <div className="tl">
                {selOrders.length === 0 && <p>No orders in this session yet.</p>}
                {selOrders.map((o) => (
                  <div className={'tl-item' + (o.version > 1 ? ' edit' : '')} key={o.id}>
                    <h5>{o.id} · {o.status} {o.version > 1 && <span className="tag amber">v{o.version} · Edited</span>}</h5>
                    <div className="tl-lines">
                      {(o.lines || []).map((L, i) => (
                        <div className="lr" key={i}><span>{L.qty} {L.unit} · {L.name || nameOf(L.sku)}</span><b>{rs((L.price || priceOf(L.sku)) * L.qty)}</b></div>
                      ))}
                      {(o.diffs || []).map((d, i) => (
                        <div className="lr changed" key={'d' + i}><span>{d.type.replace(/_/g, ' ')}: {d.name || d.sku}{d.old != null && d.new != null ? ` (${d.old} to ${d.new})` : ''}</span></div>
                      ))}
                      <div className="tl-total"><span>Total</span><b>{rs(o.total)}</b></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      )}
    </main>
  );
}
