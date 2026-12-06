'use client';
import './counter.css';
import '../chat/receipt.css';
import { useEffect, useMemo, useRef, useState } from 'react';
import QRCode from 'qrcode';
import { apiCall, ensureStore, loadLocalStore } from '../../lib/store.js';
import { initReveals } from '../../lib/reveal.js';

const rs = (n) => 'Rs ' + Number(n || 0).toLocaleString('en-US');
const fmtQty = (q) => (Number(q) === Math.round(Number(q)) ? String(Math.round(Number(q))) : String(Number(q)));
const digits = (p) => String(p || '').replace(/\D/g, '');

const FAMILY_UNITS = {
  weight: ['kg', 'g', 'paao'],
  count: ['dozen', 'piece'],
  pack: ['pack'],
  piece: ['piece'],
};
const UNIT_FAMILY = { kg: 'weight', dozen: 'count', pack: 'pack', piece: 'piece' };

function CounterReceipt({ order, customer, settings }) {
  const receiptId = 'counter-receipt-' + order.id;
  const today = new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
  function downloadPdf() {
    const node = document.getElementById(receiptId);
    if (!node) { window.print(); return; }
    const done = () => { node.classList.remove('print-target'); window.removeEventListener('afterprint', done); };
    window.addEventListener('afterprint', done);
    node.classList.add('print-target');
    setTimeout(() => window.print(), 60);
  }
  return (
    <div className="receipt" id={receiptId}>
      <div className="rc-head">
        <span className="rc-logo">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5B83D" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 7h16l-1.5 11a2 2 0 0 1-2 1.7h-9A2 2 0 0 1 5.5 18L4 7Z" /><path d="M8 10V6a4 4 0 0 1 8 0v4" /></svg>
        </span>
        <div className="rc-shop">APNA KIRYANA</div>
        <div className="rc-tag">Counter Billing · Walk-in Sale</div>
        <div className="rc-label">Official Receipt</div>
      </div>
      <hr className="rc-rule" />
      <div className="rc-meta">
        <div className="row"><span className="k">Tracking ID</span><span className="v track">{order.id}</span></div>
        <div className="row"><span className="k">Date</span><span className="v">{today}</span></div>
        {customer && <div className="row"><span className="k">Customer</span><span className="v">{customer.name} · {customer.phone}</span></div>}
        <div className="row"><span className="k">Channel</span><span className="v">Counter</span></div>
        <div className="row"><span className="k">Payment</span><span className="v">{order.payment === 'qr' ? 'QR' : 'Cash'}</span></div>
        {order.payment === 'qr' && settings && settings.payment_handle && (
          <div className="row"><span className="k">Paid to</span><span className="v">{settings.payment_provider} · {settings.payment_handle}</span></div>
        )}
        {order.cash_tendered != null && <div className="row"><span className="k">Cash received</span><span className="v">{rs(order.cash_tendered)}</span></div>}
        {order.change_due != null && <div className="row"><span className="k">Change</span><span className="v">{rs(order.change_due)}</span></div>}
      </div>
      <hr className="rc-rule" />
      <table className="rc-items">
        <thead><tr><th>Item</th><th className="r">Qty × Rate</th><th className="r">Amount</th></tr></thead>
        <tbody>
          {(order.lines || []).map((l, i) => (
            <tr key={l.sku || i}>
              <td><span className="rc-iname">{l.name || l.sku}</span>{l.bulk_applied && <span className="rc-bulk">(bulk price)</span>}</td>
              <td className="r">{fmtQty(l.qty)} {l.unit} × {rs(l.unit_price)}</td>
              <td className="r">{rs(l.line_total)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="rc-total"><span className="k">TOTAL</span><span className="v">{rs(order.total)}</span></div>
      <hr className="rc-rule" />
      <div className="rc-foot">
        <div className="rc-thanks">Thank you for shopping with Apna Kiryana.</div>
        <p>Keep your Tracking ID ({order.id}) for any question about this sale.</p>
      </div>
      <div className="rc-actions">
        <button type="button" className="rcbtn solid" onClick={downloadPdf}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 3v12" /><path d="m7 11 5 5 5-5" /><path d="M4 21h16" /></svg>
          Download PDF
        </button>
      </div>
    </div>
  );
}

export default function CounterPage() {
  const [store, setStore] = useState(null);
  const [draft, setDraft] = useState([]);       // raw lines last sent for pricing
  const [bill, setBill] = useState(null);       // engine quote {lines,total,stock_warnings}
  const [manualCode, setManualCode] = useState('');
  const [scanMsg, setScanMsg] = useState('');
  const [flash, setFlash] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [camOn, setCamOn] = useState(false);
  const [camNote, setCamNote] = useState('');
  const [reg, setReg] = useState(null);         // {barcode, name, price, unit, stock}
  const [looseSku, setLooseSku] = useState('');
  const [looseMode, setLooseMode] = useState('qty');
  const [looseQty, setLooseQty] = useState('');
  const [looseUnit, setLooseUnit] = useState('kg');
  const [looseAmount, setLooseAmount] = useState('');
  const [phone, setPhone] = useState('');
  const [payment, setPayment] = useState('cash');
  const [tendered, setTendered] = useState('');
  const [sendBill, setSendBill] = useState(false);
  const [done, setDone] = useState(null);       // {order, whatsapp_bill}
  const [qrUrl, setQrUrl] = useState('');
  const saleIdRef = useRef('CTR-' + Date.now());
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const scanTimerRef = useRef(null);
  const zxingRef = useRef(null);
  const lastScanRef = useRef({ code: '', ts: 0 });
  const draftRef = useRef([]);
  draftRef.current = draft;

  useEffect(() => { (async () => setStore(await ensureStore()))(); }, []);
  useEffect(() => { if (store) initReveals(); }, [store]);
  useEffect(() => () => stopCamera(), []);

  const settings = (store && store.settings) || { payment_provider: 'Raast', payment_handle: '' };
  const catalogItems = useMemo(() => (store ? Object.values(store.catalog || {}) : []), [store]);
  const looseItem = catalogItems.find((i) => i.sku === looseSku) || null;
  const customer = useMemo(() => {
    if (!store || !phone) return null;
    const d = digits(phone);
    return Object.values(store.customers || {}).find((c) => digits(c.phone) === d) || null;
  }, [store, phone]);
  const total = bill ? bill.total : 0;
  const change = payment === 'cash' && tendered !== '' && !Number.isNaN(Number(tendered))
    ? Number(tendered) - total : null;
  const warnings = bill ? (bill.stock_warnings || []) : [];

  // Payment QR for the exact total, from the owner's saved payment ID.
  useEffect(() => {
    if (payment !== 'qr' || !settings.payment_handle || !total) { setQrUrl(''); return; }
    const payload = [
      'Apna Kiryana - Counter Payment',
      'Pay to: ' + settings.payment_provider + ' ' + settings.payment_handle,
      'Amount: Rs ' + Number(total).toLocaleString('en-US'),
      'Reference: ' + saleIdRef.current,
    ].join('\n');
    QRCode.toDataURL(payload, { width: 220, margin: 1 }).then(setQrUrl).catch(() => setQrUrl(''));
  }, [payment, settings.payment_handle, settings.payment_provider, total]);

  function beep() {
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      const ctx = new Ctx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.frequency.value = 880;
      gain.gain.setValueAtTime(0.15, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.15);
      osc.connect(gain); gain.connect(ctx.destination);
      osc.start(); osc.stop(ctx.currentTime + 0.16);
      osc.onended = () => ctx.close();
    } catch (e) { /* sound is feedback only */ }
    setFlash(true);
    setTimeout(() => setFlash(false), 350);
    try { if (navigator.vibrate) navigator.vibrate(40); } catch (e) { /* optional */ }
  }

  async function refreshQuote(rawLines) {
    setDraft(rawLines);
    if (!rawLines.length) { setBill(null); return null; }
    const r = await apiCall({ action: 'counter_quote', store: loadLocalStore(), lines: rawLines });
    if (r && r.store) setStore(r.store);
    if (!r || !r.result || r.result.kind !== 'counter_quote') {
      setError((r && r.result && r.result.reply) || 'The bill could not be priced.');
      return null;
    }
    setError('');
    const quote = { lines: r.result.lines, total: r.result.total, stock_warnings: r.result.stock_warnings || [] };
    setBill(quote);
    return quote;
  }

  // Add a quantity of a known item (scan or tap), expressed in the
  // item's own unit. Existing priced lines are rebuilt as raw lines
  // first, so the engine re-prices the merged bill (bulk included).
  async function addItemQty(item, qty) {
    const raw = (bill ? bill.lines : []).map((l) => ({ sku: l.sku, qty: l.qty, unit: l.unit }));
    const found = raw.find((l) => l.sku === item.sku);
    if (found) found.qty = Math.round((found.qty + qty) * 1000) / 1000;
    else raw.push({ sku: item.sku, qty, unit: item.unit });
    await refreshQuote(raw);
    setScanMsg(item.name + ' added to the bill.');
  }

  async function handleCode(codeRaw) {
    const code = String(codeRaw || '').replace(/[\s-]+/g, '');
    if (!code || busy) return;
    const now = Date.now();
    if (lastScanRef.current.code === code && now - lastScanRef.current.ts < 2500) return;
    lastScanRef.current = { code, ts: now };
    setBusy(true);
    try {
      const r = await apiCall({ action: 'counter_lookup', store: loadLocalStore(), barcode: code });
      if (r && r.store) setStore(r.store);
      if (r && r.result && r.result.found && r.result.item) {
        beep();
        await addItemQty(r.result.item, 1);
      } else {
        setReg({ barcode: code, name: '', price: '', unit: 'pack', stock: '1' });
        setScanMsg('New barcode ' + code + '. Register it once and it scans straight in next time.');
      }
    } finally { setBusy(false); }
  }

  async function startCamera() {
    setCamNote('');
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setCamNote('This browser cannot open the camera. Use manual barcode entry below.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false });
      streamRef.current = stream;
      const video = videoRef.current;
      if (!video) return;
      video.srcObject = stream;
      await video.play();
      setCamOn(true);
      if ('BarcodeDetector' in window) {
        const detector = new window.BarcodeDetector({ formats: ['ean_13', 'ean_8', 'upc_a', 'upc_e', 'code_128', 'code_39', 'qr_code'] });
        setCamNote('Camera scanning is on (built-in detector).');
        scanTimerRef.current = setInterval(async () => {
          try {
            const codes = await detector.detect(video);
            if (codes && codes.length) handleCode(codes[0].rawValue);
          } catch (e) { /* a missed frame is not an error */ }
        }, 300);
      } else {
        setCamNote('Camera scanning is on (fallback reader).');
        const mod = await import('@zxing/browser');
        const reader = new mod.BrowserMultiFormatReader();
        zxingRef.current = await reader.decodeFromVideoElement(video, (result) => {
          if (result) handleCode(result.getText());
        });
      }
    } catch (e) {
      setCamNote('Camera access was blocked. Allow the camera, or use manual barcode entry below.');
    }
  }

  function stopCamera() {
    if (scanTimerRef.current) { clearInterval(scanTimerRef.current); scanTimerRef.current = null; }
    if (zxingRef.current && zxingRef.current.stop) { try { zxingRef.current.stop(); } catch (e) { /* already stopped */ } zxingRef.current = null; }
    if (streamRef.current) { streamRef.current.getTracks().forEach((t) => t.stop()); streamRef.current = null; }
    setCamOn(false);
  }

  async function submitRegistration() {
    if (!reg) return;
    const price = Number(reg.price);
    const stock = Number(reg.stock);
    if (!reg.name.trim() || !(price > 0) || Number.isNaN(stock) || stock < 0) {
      setError('Registration needs a name, a price above zero, and the stock on the shelf.');
      return;
    }
    setBusy(true);
    try {
      const r = await apiCall({ action: 'counter_register', store: loadLocalStore(), barcode: reg.barcode, name: reg.name.trim(), price, unit: reg.unit, stock });
      if (r && r.store) setStore(r.store);
      if (!r || !r.result || r.result.kind !== 'counter_registered') {
        setError((r && r.result && r.result.reply) || 'The product could not be saved.');
        return;
      }
      const item = r.result.item;
      setReg(null);
      beep();
      await addItemQty(item, 1);
    } finally { setBusy(false); }
  }

  async function addLoose() {
    if (!looseItem) { setError('Choose the loose item first.'); return; }
    let raw;
    if (looseMode === 'amount') {
      const amount = Number(looseAmount);
      if (!(amount > 0)) { setError('Enter the rupee amount for the loose item.'); return; }
      raw = { sku: looseItem.sku, amount };
    } else {
      const qty = Number(looseQty);
      if (!(qty > 0)) { setError('Enter the quantity for the loose item.'); return; }
      raw = { sku: looseItem.sku, qty, unit: looseUnit };
    }
    // Rebuild the bill from the priced lines, then append the new
    // loose line as its own raw line (its unit or amount intact).
    // The engine converts units and merges by SKU before pricing,
    // so the merged quantity is what bulk rules see.
    const lines = (bill ? bill.lines : []).map((l) => ({ sku: l.sku, qty: l.qty, unit: l.unit }));
    lines.push(raw);
    await refreshQuote(lines);
    setLooseQty(''); setLooseAmount('');
    setScanMsg(looseItem.name + ' added to the bill.');
  }

  async function editLineQty(line, qtyStr) {
    const qty = Number(qtyStr);
    const raw = bill.lines.map((l) => ({ sku: l.sku, qty: l.qty, unit: l.unit }));
    if (!(qty > 0)) return;
    const target = raw.find((l) => l.sku === line.sku);
    if (target) target.qty = qty;
    await refreshQuote(raw);
  }

  async function removeLine(line) {
    const raw = bill.lines.filter((l) => l.sku !== line.sku).map((l) => ({ sku: l.sku, qty: l.qty, unit: l.unit }));
    await refreshQuote(raw);
  }

  async function completeSale() {
    if (!bill || !bill.lines.length || busy) return;
    if (warnings.length) { setError('A line is above the stock on the shelf. Fix the bill first.'); return; }
    if (payment === 'cash' && tendered !== '' && change !== null && change < 0) {
      setError('Cash received is less than the total.'); return;
    }
    setBusy(true);
    setError('');
    try {
      const raw = bill.lines.map((l) => ({ sku: l.sku, qty: l.qty, unit: l.unit }));
      const r = await apiCall({
        action: 'counter_sale', store: loadLocalStore(), lines: raw,
        phone: phone.trim() || undefined, payment,
        cash_tendered: payment === 'cash' && tendered !== '' ? Number(tendered) : undefined,
        sale_id: saleIdRef.current, send_whatsapp_bill: sendBill && !!phone.trim(),
      });
      if (r && r.store) setStore(r.store);
      if (!r || !r.result || r.result.kind !== 'counter_sale_completed') {
        setError((r && r.result && r.result.reply) || 'The sale could not be completed.');
        return;
      }
      setDone({ order: r.result.order, whatsapp_bill: r.result.whatsapp_bill || { attempted: false, sent: false } });
      setBill(null); setDraft([]); setTendered(''); setSendBill(false);
      stopCamera();
    } finally { setBusy(false); }
  }

  function newBill() {
    saleIdRef.current = 'CTR-' + Date.now();
    setDone(null); setPhone(''); setPayment('cash'); setError(''); setScanMsg('');
  }

  if (!store) return <main className="countermain"><p style={{ padding: '120px 24px', textAlign: 'center', fontWeight: 700 }}>Loading the counter...</p></main>;

  const looseUnits = FAMILY_UNITS[UNIT_FAMILY[looseItem ? looseItem.unit : 'kg']] || ['kg'];

  return (
    <main className="countermain">
      <div className="pagehead">
        <div>
          <h2><span className="rv">Counter Billing</span></h2>
          <p><span className="rv">Scan, bill, and take payment at the counter. Stock and the ledger are the same ones WhatsApp orders use.</span></p>
        </div>
        <div className="sp"></div>
        <span className="livechip rv"><i></i>Shared stock</span>
      </div>

      {done ? (
        <section className="donecard rv in">
          <h3>Sale completed · {done.order.id}</h3>
          <p className="donemsg">
            Total {rs(done.order.total)} · {done.order.payment === 'qr' ? 'QR payment' : 'Cash'}
            {done.order.change_due != null ? ' · Change ' + rs(done.order.change_due) : ''}
            {' '}· Stock has been updated.
          </p>
          {done.whatsapp_bill.attempted && (
            <p className="donemsg">{done.whatsapp_bill.sent
              ? 'The bill was sent to the customer on WhatsApp.'
              : 'The WhatsApp bill could not be sent (' + (done.whatsapp_bill.error || 'send failed') + '). The sale itself is complete; the receipt below can be printed instead.'}</p>
          )}
          <CounterReceipt order={done.order} customer={customer} settings={settings} />
          <button className="btn btn-primary" style={{ marginTop: 16, minHeight: 48 }} onClick={newBill}>Start a new bill</button>
        </section>
      ) : (
        <div className="countergrid">
          <div className="colstack">
            <section className={'panel rv' + (flash ? ' flash' : '')}>
              <div className="cardhead"><h3>Scan items</h3><div className="sp"></div>{camOn
                ? <button className="btn btn-ghost" style={{ minHeight: 44 }} onClick={stopCamera}>Stop camera</button>
                : <button className="btn btn-green" style={{ minHeight: 44 }} onClick={startCamera}>Start camera</button>}</div>
              <div className="camerabox">
                <video ref={videoRef} muted playsInline className={camOn ? 'on' : ''} />
                {!camOn && <p className="camplaceholder">Camera is off. Start it to scan barcodes, or type a barcode below.</p>}
              </div>
              {camNote && <p className="note">{camNote}</p>}
              <form className="manualrow" onSubmit={(e) => { e.preventDefault(); handleCode(manualCode); setManualCode(''); }}>
                <input value={manualCode} onChange={(e) => setManualCode(e.target.value)} placeholder="Barcode or shop code, e.g. 100004" aria-label="Barcode" inputMode="numeric" />
                <button className="btn btn-green" style={{ minHeight: 48 }} type="submit" disabled={busy}>Add</button>
              </form>
              {scanMsg && <p className="scanmsg" role="status">{scanMsg}</p>}
            </section>

            {reg && (
              <section className="panel rv in regpanel">
                <div className="cardhead"><h3>New product · first scan</h3></div>
                <p className="note">Barcode <b>{reg.barcode}</b> is not in the catalog yet. Register it once; after this it scans straight in.</p>
                <div className="reggrid">
                  <label>Product name<input value={reg.name} onChange={(e) => setReg({ ...reg, name: e.target.value })} placeholder="e.g. Desi Ghee (500g)" /></label>
                  <label>Price (Rs)<input type="number" min="0" step="any" value={reg.price} onChange={(e) => setReg({ ...reg, price: e.target.value })} placeholder="850" /></label>
                  <label>Unit
                    <select value={reg.unit} onChange={(e) => setReg({ ...reg, unit: e.target.value })}>
                      <option value="pack">pack</option><option value="piece">piece</option>
                      <option value="kg">kg</option><option value="dozen">dozen</option>
                    </select></label>
                  <label>Stock on the shelf<input type="number" min="0" step="any" value={reg.stock} onChange={(e) => setReg({ ...reg, stock: e.target.value })} /></label>
                </div>
                <div className="regbtns">
                  <button className="btn btn-green" style={{ minHeight: 48 }} onClick={submitRegistration} disabled={busy}>Save and add to bill</button>
                  <button className="btn btn-ghost" style={{ minHeight: 48 }} onClick={() => setReg(null)}>Cancel</button>
                </div>
              </section>
            )}

            <section className="panel rv">
              <div className="cardhead"><h3>Loose goods</h3></div>
              <p className="note">Open items like rice and sugar, by weight or by the rupee amount the customer asks for.</p>
              <div className="loosegrid">
                <label>Item
                  <select value={looseSku} onChange={(e) => { const it = catalogItems.find((i) => i.sku === e.target.value); setLooseSku(e.target.value); if (it) setLooseUnit(it.unit); }}>
                    <option value="">Choose an item...</option>
                    {catalogItems.map((it) => <option key={it.sku} value={it.sku}>{it.name} · {rs(it.price)}/{it.unit}</option>)}
                  </select></label>
                <label>How
                  <select value={looseMode} onChange={(e) => setLooseMode(e.target.value)}>
                    <option value="qty">By quantity</option><option value="amount">By rupee amount</option>
                  </select></label>
                {looseMode === 'qty' ? (
                  <>
                    <label>Quantity<input type="number" min="0" step="any" value={looseQty} onChange={(e) => setLooseQty(e.target.value)} placeholder="500" /></label>
                    <label>Unit
                      <select value={looseUnit} onChange={(e) => setLooseUnit(e.target.value)}>
                        {looseUnits.map((u) => <option key={u} value={u}>{u}</option>)}
                      </select></label>
                  </>
                ) : (
                  <label>Amount (Rs)<input type="number" min="0" step="any" value={looseAmount} onChange={(e) => setLooseAmount(e.target.value)} placeholder="310" /></label>
                )}
              </div>
              <button className="btn btn-green" style={{ minHeight: 48, marginTop: 12 }} onClick={addLoose} disabled={busy}>Add loose item</button>
            </section>
          </div>

          <section className="panel rv billpanel">
            <div className="cardhead"><h3>The bill</h3><div className="sp"></div><span className="livechip"><i></i>Priced by the engine</span></div>
            {!bill && <p className="note">Nothing scanned yet. The first scan starts the bill.</p>}
            {bill && bill.lines.map((l) => (
              <div className="billrow" key={l.sku}>
                <div className="bmain">
                  <b>{l.name}</b>
                  <span>{rs(l.unit_price)} per {l.unit}{l.bulk_applied ? ' · bulk price' : ''}{l.amount ? ' · asked for ' + rs(l.amount) : ''}</span>
                </div>
                <label className="qtybox">
                  <input type="number" min="0" step="any" defaultValue={l.qty} key={l.sku + ':' + l.qty}
                    onBlur={(e) => editLineQty(l, e.target.value)}
                    onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur(); }}
                    aria-label={'Quantity for ' + l.name} />
                  <span>{l.unit}</span>
                </label>
                <b className="btotal">{rs(l.line_total)}</b>
                <button className="btn btn-ghost removebtn" style={{ minHeight: 44 }} onClick={() => removeLine(l)} aria-label={'Remove ' + l.name}>Remove</button>
              </div>
            ))}
            {warnings.map((w) => <p className="warnline" key={w.sku}>{w.message} Lower the quantity or remove the line.</p>)}
            {bill && (
              <>
                <div className="totalrow2"><span>Total</span><b>{rs(total)}</b></div>
                <div className="paygrid">
                  <label>Customer phone (optional)
                    <input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+92 3xx xxxxxxx" inputMode="tel" />
                  </label>
                  {customer && <p className="note">Known customer: <b>{customer.name}</b>. This sale joins their order memory.</p>}
                  <label>Payment
                    <select value={payment} onChange={(e) => setPayment(e.target.value)}>
                      <option value="cash">Cash</option><option value="qr">QR payment</option>
                    </select></label>
                  {payment === 'cash' ? (
                    <>
                      <label>Cash received (Rs)
                        <input type="number" min="0" step="any" value={tendered} onChange={(e) => setTendered(e.target.value)} placeholder={String(total)} />
                      </label>
                      {change !== null && <p className={change < 0 ? 'warnline' : 'changenote'}>{change < 0 ? 'Still short by ' + rs(-change) + '.' : 'Change to return: ' + rs(change)}</p>}
                    </>
                  ) : settings.payment_handle ? (
                    <div className="qrbox">
                      {qrUrl ? <img src={qrUrl} alt={'Payment QR for ' + rs(total)} width="220" height="220" /> : <p className="note">Preparing the QR...</p>}
                      <p className="note">{settings.payment_provider} · {settings.payment_handle} · {rs(total)}</p>
                      <p className="note">The customer scans this code to see the shop payment ID and the exact amount.</p>
                    </div>
                  ) : (
                    <p className="warnline">No payment ID is saved yet. Add your Raast, JazzCash or Easypaisa payment ID in Profile and Settings, then this QR appears here.</p>
                  )}
                  <label className="checkrow">
                    <input type="checkbox" checked={sendBill} disabled={!phone.trim()} onChange={(e) => setSendBill(e.target.checked)} />
                    <span>Send the bill on WhatsApp{phone.trim() ? '' : ' (needs the customer phone)'}</span>
                  </label>
                </div>
                {error && <p className="warnline" role="alert">{error}</p>}
                <button className="btn btn-primary completebtn" style={{ minHeight: 52 }} onClick={completeSale} disabled={busy || warnings.length > 0}>
                  {busy ? 'Completing...' : 'Complete sale · ' + rs(total)}
                </button>
              </>
            )}
            {!bill && error && <p className="warnline" role="alert">{error}</p>}
          </section>
        </div>
      )}
    </main>
  );
}
