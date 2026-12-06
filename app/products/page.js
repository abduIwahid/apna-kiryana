'use client';
import './products.css';
import { useEffect, useMemo, useState } from 'react';
import { ensureStore } from '../../lib/store.js';
import { initReveals } from '../../lib/reveal.js';

const rs = (n) => 'Rs ' + Number(n || 0).toLocaleString('en-US');

function sackArt(label, sub, band) {
  return `<svg width="86" height="92" viewBox="0 0 96 96"><path d="M22 30 Q18 78 30 86 L66 86 Q78 78 74 30 L60 20 Q48 26 36 20 Z" fill="#EAD9A8" stroke="#C9B271" stroke-width="2"/><path d="M36 20 Q48 27 60 20 L58 12 Q48 17 38 12 Z" fill="#B45309"/><rect x="28" y="46" width="40" height="26" rx="4" fill="#FFFDF6" stroke="#D9C98F"/><rect x="28" y="46" width="40" height="7" fill="${band}"/><text x="48" y="64" text-anchor="middle" font-family="Plus Jakarta Sans,system-ui" font-size="8" font-weight="800" fill="#0E4527">${label}</text><text x="48" y="73" text-anchor="middle" font-family="Plus Jakarta Sans,system-ui" font-size="6.5" font-weight="700" fill="#7C7462">${sub}</text></svg>`;
}
function cartonArt(top, body, label) {
  return `<svg width="70" height="92" viewBox="0 0 80 96"><path d="M22 26 L40 10 L58 26 L58 30 L22 30 Z" fill="${top}"/><rect x="22" y="30" width="36" height="56" rx="3" fill="${body}"/><rect x="22" y="30" width="36" height="12" fill="${top}"/><text x="40" y="58" text-anchor="middle" font-family="Plus Jakarta Sans,system-ui" font-size="8.5" font-weight="800" fill="#FFF9EA">${label}</text><text x="40" y="70" text-anchor="middle" font-family="Plus Jakarta Sans,system-ui" font-size="7" font-weight="700" fill="#FFF9EA" opacity=".85">1 LITRE</text></svg>`;
}
const eggArt = '<svg width="104" height="80" viewBox="0 0 110 74"><rect x="6" y="34" width="98" height="30" rx="6" fill="#C98F3D"/><rect x="6" y="34" width="98" height="9" fill="#B45309"/><ellipse cx="28" cy="32" rx="12" ry="15" fill="#FFF6DE" stroke="#E3D3A0" stroke-width="2"/><ellipse cx="55" cy="30" rx="12" ry="15" fill="#FFFDF6" stroke="#E3D3A0" stroke-width="2"/><ellipse cx="82" cy="32" rx="12" ry="15" fill="#FFF6DE" stroke="#E3D3A0" stroke-width="2"/></svg>';
function artFor(it) {
  if (it.category === 'milk') return cartonArt('#166534', '#1E7A46', (it.name.split(' ')[0] || 'MILK').toUpperCase());
  if (it.category === 'eggs') return eggArt;
  if (it.category === 'sugar') return sackArt('SUGAR', 'REFINED', '#7C7462');
  return sackArt('BASMATI', 'RICE', '#166534');
}

export default function ProductsPage() {
  const [store, setStore] = useState(null);
  const [catFilter, setCatFilter] = useState('all');
  const [sel, setSel] = useState(null);

  useEffect(() => { (async () => setStore(await ensureStore()))(); }, []);
  useEffect(() => { if (store) initReveals(); }, [store]);

  const items = useMemo(() => (store ? Object.entries(store.catalog || {}) : []), [store]);
  const cats = useMemo(() => ['all', ...new Set(items.map(([, it]) => it.category).filter(Boolean))], [items]);

  if (!store) return <main><p style={{ padding: '120px 24px', textAlign: 'center', fontWeight: 700 }}>Loading the shelves...</p></main>;

  const threshold = (store.rules && store.rules.low_stock_threshold) || 5;
  const shown = items.filter(([, it]) => catFilter === 'all' || it.category === catFilter);
  const selItem = sel ? store.catalog[sel] : null;
  const usualCount = sel ? Object.values(store.customers || {}).filter((c) => (c.usual || []).includes(sel)).length : 0;

  return (
    <main>
      <div className="phead rv">
        <h1>Products</h1>
        <p>Everything on the shelf, priced for today. Live stock is checked before any order is confirmed.</p>
      </div>

      <div className="chips rv">
        {cats.map((c) => (
          <button key={c} className={'chip' + (catFilter === c ? ' on' : '')} onClick={() => setCatFilter(c)}>
            {c === 'all' ? 'All' : c.charAt(0).toUpperCase() + c.slice(1)}
          </button>
        ))}
      </div>

      <div className="grid">
        {shown.map(([sku, it]) => {
          const cap = Math.max(60, it.stock);
          const pct = Math.round((it.stock / cap) * 100);
          const state = it.stock === 0 ? 'out' : (it.stock <= threshold ? 'low' : '');
          return (
            <article key={sku} className="prod rv" onClick={() => setSel(sku)}>
              <div className="art" dangerouslySetInnerHTML={{ __html: artFor(it) }}></div>
              <h3>{it.name}</h3>
              <div className="sku">{sku} · Sold by the {it.unit}{it.barcode ? ' · Barcode ' + it.barcode : ''}</div>
              <div className="pricerow"><b>{rs(it.price)}</b><span>per {it.unit}</span></div>
              {it.bulk
                ? <span className="bulk">Bulk · {it.bulk.min_qty}+ {it.unit}: {rs(it.bulk.price)}/{it.unit}</span>
                : it.piece_price
                  ? <span className="bulk">{rs(it.piece_price)} per piece</span>
                  : <span className="bulk">No bulk price</span>}
              <div className="stock">
                <div className="lab"><span>{it.stock === 0 ? 'Stock' : 'On the shelf'}</span><b>{it.stock} {it.unit}{it.stock === 1 ? '' : 's'}</b></div>
                <div className="meter"><i style={{ width: pct + '%' }} className={state || undefined}></i></div>
              </div>
              {it.stock === 0 && <div className="oos"><span>Out of stock</span></div>}
              {it.stock > 0 && it.stock <= threshold && <div className="oos"><span>Running low</span></div>}
            </article>
          );
        })}
      </div>

      {selItem && (
        <section className="detail rv in">
          <div>
            <h2>{selItem.name}</h2>
            <p className="dsub">SKU {sel} · Sold by the {selItem.unit} · Category: {selItem.category}{selItem.barcode ? ' · Barcode: ' + selItem.barcode : ' · No barcode yet (the counter registers it on first scan)'}</p>
            <div className="dgrid">
              <div className="dfact"><label>Price today</label><b>{rs(selItem.price)} / {selItem.unit}</b><small>Checked before every order</small></div>
              <div className="dfact"><label>Bulk price</label>
                {selItem.bulk
                  ? <><b>{rs(selItem.bulk.price)} / {selItem.unit}</b><small>On {selItem.bulk.min_qty} {selItem.unit} and above</small></>
                  : <><b>No bulk price</b><small>{selItem.piece_price ? rs(selItem.piece_price) + ' per piece' : 'Sold at the daily rate'}</small></>}
              </div>
              <div className="dfact"><label>On the shelf</label><b>{selItem.stock} {selItem.unit}{selItem.stock === 1 ? '' : 's'}</b><small>{selItem.stock === 0 ? 'Out of stock' : selItem.stock <= threshold ? 'Running low' : 'Healthy stock'}</small></div>
              <div className="dfact"><label>Usual for</label><b>{usualCount} customer{usualCount === 1 ? '' : 's'}</b><small>From saved customer habits</small></div>
            </div>
            <div style={{ marginTop: 18 }}>
              <h4>Customers also call it</h4>
              <div className="aliases">{(selItem.aliases || []).map((a) => <span key={a}>{a}</span>)}</div>
            </div>
            {(selItem.aliases || []).length > 0 && (
              <p className="dnote">When a customer says <b>{selItem.aliases[0]}</b>, the desk matches it to this item. If the choice would change the price, the customer is asked one clear question first.</p>
            )}
          </div>
          <div>
            <h4>Quick facts</h4>
            <div className="dfact"><label>Unit</label><b>{selItem.unit}</b><small>Bulk threshold: {selItem.bulk ? selItem.bulk.min_qty + ' ' + selItem.unit : 'none'}</small></div>
            <div className="dfact" style={{ marginTop: 14 }}><label>Stock</label><b>{selItem.stock} {selItem.unit}{selItem.stock === 1 ? '' : 's'}</b><small>{selItem.piece_price ? 'Piece price: ' + rs(selItem.piece_price) : 'No piece price set'}</small></div>
          </div>
        </section>
      )}
    </main>
  );
}
