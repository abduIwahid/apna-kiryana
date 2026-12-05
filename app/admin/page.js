'use client';
import './admin.css';
import { useEffect, useState } from 'react';
import { ensureStore, saveStore, apiCall } from '../../lib/store.js';
import { initReveals } from '../../lib/reveal.js';

const rs = (n) => 'Rs ' + Number(n || 0).toLocaleString('en-US');

export default function AdminPage() {
  const [store, setStore] = useState(null);
  const [draft, setDraft] = useState({});
  const [saved, setSaved] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);
  const [resetting, setResetting] = useState(false);

  useEffect(() => {
    (async () => {
      const s = await ensureStore();
      setStore(s);
      const d = {};
      Object.entries(s.catalog || {}).forEach(([sku, it]) => { d[sku] = { price: it.price, stock: it.stock }; });
      setDraft(d);
    })();
  }, []);
  useEffect(() => { if (store) initReveals(); }, [store]);

  if (!store) return <main><p style={{ padding: '120px 24px', textAlign: 'center', fontWeight: 700 }}>Loading admin...</p></main>;

  const rules = store.rules || {};
  const threshold = rules.low_stock_threshold || 5;
  const sanity = (rules.sanity && rules.sanity.household) || {};
  const corrections = Object.entries(store.corrections || {});

  const saveCatalog = () => {
    const catalog = { ...store.catalog };
    Object.entries(draft).forEach(([sku, v]) => {
      if (catalog[sku]) catalog[sku] = { ...catalog[sku], price: Number(v.price) || 0, stock: Number(v.stock) || 0 };
    });
    const s2 = { ...store, catalog };
    saveStore(s2); setStore(s2); setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  const deleteCorrection = (term) => {
    const c2 = { ...store.corrections };
    delete c2[term];
    const s2 = { ...store, corrections: c2 };
    saveStore(s2); setStore(s2);
  };

  const reset = async () => {
    if (!confirmReset) { setConfirmReset(true); return; }
    setResetting(true);
    const r = await apiCall({ action: 'reset', store: null });
    const s = (r && r.store) || (await ensureStore());
    setStore(s);
    const d = {};
    Object.entries(s.catalog || {}).forEach(([sku, it]) => { d[sku] = { price: it.price, stock: it.stock }; });
    setDraft(d);
    setConfirmReset(false); setResetting(false);
  };

  const badgeFor = (stock) => stock === 0
    ? <span className="badge oos">Out of stock</span>
    : stock <= threshold
      ? <span className="badge low">Running low</span>
      : <span className="badge ok">In stock</span>;

  return (
    <main>
      <div className="pagehead">
        <h2><span className="rv">Admin</span></h2>
        <p><span className="rv">Shop profile, catalog, safety rules, and learned corrections. Changes here apply to every new order.</span></p>
      </div>

      <section className="topgrid">
        <div className="shopcard rv">
          <div className="shopbanner rv"><div className="sbimg"></div><span className="open"><i></i>Shop open</span></div>
          <div className="shoprow">
            <div>
              <h3>Apna Kiryana</h3>
              <p>Kiryana and wholesale · Attock, Punjab</p>
            </div>
          </div>
          <div className="kvgrid">
            <div className="kv rv"><label>WhatsApp number</label><b>+92 300 1234567 <span className="conn"><i></i>Connected</span></b><small>Orders arrive here and on the dashboard</small></div>
            <div className="kv rv"><label>City</label><b>Attock</b><small>Delivery inside the city only</small></div>
            <div className="kv rv"><label>Catalog</label><b>{Object.keys(store.catalog || {}).length} products</b><small>Edited below, saved to this session</small></div>
            <div className="kv rv"><label>Customers</label><b>{Object.keys(store.customers || {}).length} accounts</b><small>Credit records stay private to your shop</small></div>
          </div>
        </div>

        <div className="rules rv">
          <div className="cardhead"><h3>Safety rules</h3></div>
          <div className="rule rv">
            <div><b>Duplicate window</b><p>The same order from the same number inside this window is flagged, never entered twice.</p></div>
            <div className="val"><b>{Math.round((rules.duplicate_window_seconds || 0) / 60)} min</b><small>{rules.duplicate_window_seconds} seconds</small></div>
          </div>
          <div className="rule rv">
            <div><b>Low-stock threshold</b><p>Any item at or below this level raises an alert on the dashboard.</p></div>
            <div className="val"><b>{threshold} units</b><small>per item</small></div>
          </div>
          <div className="rule rv">
            <div><b>New number credit</b><p>A number with no record gets no automatic credit. Every such request waits in your decision queue.</p></div>
            <div className="val"><b>{rs(rules.new_customer_credit_max_auto || 0)}</b><small>auto credit</small></div>
          </div>
          <div className="rule rv">
            <div><b>Quantity sanity check</b><p>Household orders above these amounts trigger one clear question first.</p></div>
            <div className="val"><b>{sanity.kg || '-'} kg</b><small>{sanity.dozen || '-'} dozen · {sanity.pack || '-'} packs</small></div>
          </div>
          <div className="rule rv">
            <div><b>Complaint routing</b><p>Messages matching these words always come to you, never to the bot.</p></div>
            <div className="val"><b>{(rules.complaint_keywords || []).length} words</b><small>{(rules.complaint_keywords || []).slice(0, 4).join(', ')}</small></div>
          </div>
        </div>
      </section>

      <section className="catalog band rv">
        <div className="cardhead">
          <h3>Catalog manager</h3>
          <div className="sp"></div>
          <button className="btn btn-add" onClick={saveCatalog} style={{ minHeight: 44 }}>{saved ? 'Saved' : 'Save changes'}</button>
        </div>
        <div className="tblwrap">
          <table>
            <thead>
              <tr><th>Product</th><th>Customers also say</th><th>Unit</th><th>Price (Rs)</th><th>Bulk price</th><th>Stock</th><th>Status</th></tr>
            </thead>
            <tbody>
              {Object.entries(store.catalog || {}).map(([sku, it]) => (
                <tr key={sku}>
                  <td><span className="pname">{it.name}</span><br /><span className="psku">{sku} · {it.category}{it.piece_price ? ' · ' + rs(it.piece_price) + ' per piece' : ''}</span></td>
                  <td className="alias">{(it.aliases || []).filter((a) => !/[^\x00-\x7F]/.test(a)).join(', ')}</td>
                  <td>{it.unit}</td>
                  <td><input className="cellinput" type="number" min="0" aria-label={'Price for ' + it.name}
                    value={draft[sku] ? draft[sku].price : it.price}
                    onChange={(e) => setDraft({ ...draft, [sku]: { ...draft[sku], price: e.target.value } })} /></td>
                  <td><span className="bulk">{it.bulk ? rs(it.bulk.price) + ' at ' + it.bulk.min_qty + '+ ' + it.unit : 'No bulk price'}</span></td>
                  <td><input className="cellinput stock" type="number" min="0" aria-label={'Stock for ' + it.name}
                    value={draft[sku] ? draft[sku].stock : it.stock}
                    onChange={(e) => setDraft({ ...draft, [sku]: { ...draft[sku], stock: e.target.value } })} /></td>
                  <td>{badgeFor(Number(draft[sku] ? draft[sku].stock : it.stock) || 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {saved && <p style={{ fontWeight: 700, marginTop: 12 }}>Catalog saved. New orders will use these prices and stock levels.</p>}
      </section>

      <section className="botgrid band">
        <div className="team rv">
          <div className="cardhead"><h3>Learned corrections</h3><div className="sp"></div><span style={{ fontSize: 12, fontWeight: 700 }}>{corrections.length} saved</span></div>
          {corrections.length === 0 && <p style={{ fontWeight: 600 }}>No corrections yet. Teach the desk a word from the dashboard decision queue and it will appear here.</p>}
          {corrections.map(([term, sku]) => (
            <div className="member" key={term}>
              <div><h4>{term}</h4><p>Means {store.catalog[sku] ? store.catalog[sku].name : sku} ({sku})</p></div>
              <div className="sp"></div>
              <button className="btn btn-pause" style={{ minHeight: 44 }} onClick={() => deleteCorrection(term)}>Delete</button>
            </div>
          ))}
        </div>

        <div className="danger rv">
          <div className="cardhead"><h3>Danger zone</h3></div>
          <div className="ditem rv">
            <div>
              <b>Reset demo data</b>
              <p>Restores the original catalog, the 10 seed customers, and clears today&apos;s orders. This cannot be undone.</p>
            </div>
            <button className="btn btn-reset" style={{ minHeight: 44 }} disabled={resetting} onClick={reset}>
              {resetting ? 'Resetting...' : confirmReset ? 'Tap again to confirm reset' : 'Reset demo data'}
            </button>
          </div>
          {confirmReset && !resetting && <p style={{ fontWeight: 700 }}>Are you sure? Tap the button once more to wipe this session back to the seed data.</p>}
        </div>
      </section>
    </main>
  );
}
