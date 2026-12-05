'use client';
import { useEffect, useMemo, useRef, useState } from 'react';
import { apiCall, ensureStore, loadLocalStore, recordTraceFromResult } from '../../lib/store';
import { getSession } from '../../lib/roles';
import './voice.css';
import './receipt.css';

const EXAMPLES = ['2 kg chawal, dedh dozen anday', 'The usual, please', 'One pack of milk and 1 kg sugar'];
const DEFAULT_PHONE = '+92-300-5550192';
const rs = (n) => 'Rs ' + Number(n || 0).toLocaleString('en-US');
const initials = (name) => (name || '?').split(' ').map((w) => w[0]).slice(0, 2).join('').toUpperCase();
const nowTime = () => new Date().toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });

function Receipt({ order, customer, time, receiptId }) {
  const lines = order.lines || [];
  const removed = order.removed_lines || [];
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
        <div className="rc-tag">Smart Order Desk · WhatsApp Ordering</div>
        <div className="rc-label">Official Receipt{order.version > 1 ? ' · Invoice Version ' + order.version : ''}</div>
      </div>
      <hr className="rc-rule" />
      <div className="rc-meta">
        <div className="row"><span className="k">Tracking ID</span><span className="v track">{order.id}</span></div>
        <div className="row"><span className="k">Date</span><span className="v">{today}{time ? ' · ' + time : ''}</span></div>
        {customer && <div className="row"><span className="k">Customer</span><span className="v">{customer.name} · {customer.phone}</span></div>}
        <div className="row"><span className="k">Status</span><span className="v">{String(order.status || 'CONFIRMED').toUpperCase()}</span></div>
      </div>
      <hr className="rc-rule" />
      <table className="rc-items">
        <thead><tr><th>Item</th><th className="r">Qty × Rate</th><th className="r">Amount</th></tr></thead>
        <tbody>
          {lines.map((l, i) => (
            <tr key={l.sku || i}>
              <td><span className="rc-iname">{l.name || l.sku}</span>{l.bulk_applied && <span className="rc-bulk">(bulk price)</span>}</td>
              <td className="r">{l.qty} {l.unit} × {rs(l.unit_price)}</td>
              <td className="r">{rs(l.line_total)}</td>
            </tr>
          ))}
          {removed.map((l, i) => (
            <tr key={'rr' + i} className="rc-removed">
              <td><span className="rc-iname">{l.name || l.sku}</span></td>
              <td className="r">Removed</td>
              <td className="r">Rs 0</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="rc-total"><span className="k">{order.version > 1 ? 'NEW TOTAL' : 'TOTAL'}</span><span className="v">{rs(order.total)}</span></div>
      {customer && (
        <p className="rc-credit">Credit balance after this order: {rs(customer.credit_balance)} of your {rs(customer.credit_limit)} limit.</p>
      )}
      <hr className="rc-rule" />
      <div className="rc-foot">
        <div className="rc-thanks">Thank you for shopping with Apna Kiryana.</div>
        <p>Keep your Tracking ID ({order.id}) to follow this order at the shop desk.</p>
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

function OrderCard({ order, customer, time }) {
  const [showReceipt, setShowReceipt] = useState(false);
  if (!order) return null;
  const lines = order.lines || [];
  const changedSks = order.changed_skus || order.changed || [];
  const isChanged = (l) => l.changed || l.updated || (Array.isArray(changedSks) && changedSks.includes(l.sku));
  const creditAfter = customer ? customer.credit_balance : null;
  const receiptId = 'receipt-' + order.id + '-v' + (order.version || 1);
  return (
    <div className="ecard">
      <div className="eh">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#166534" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M20 6 9 17l-5-5" /></svg>
        <b>{order.version && order.version > 1 ? 'Invoice' : 'Order confirmed'}</b>
        {order.version > 1 && <span className="chip v2">Version {order.version}</span>}
        <span className="chip ok">{order.id}{order.status ? ' · ' + order.status : ''}</span>
      </div>
      {lines.map((l, i) => (
        <div key={l.sku || i} className={'orow' + (isChanged(l) ? ' changed' : '') + (l.removed ? ' removed' : '')}>
          <span className="nm">{isChanged(l) && <span className="star">* </span>}{l.name || l.sku}</span>
          <span className="dt">{l.qty} {l.unit} x {rs(l.unit_price)}</span>
          <span className="pr">{rs(l.line_total)}</span>
        </div>
      ))}
      {(order.removed_lines || []).map((l, i) => (
        <div key={'r' + i} className="orow removed">
          <span className="nm">{l.name || l.sku}</span><span className="dt">removed</span><span className="pr">Rs 0</span>
        </div>
      ))}
      <div className="totalrow"><span>{order.version > 1 ? 'New total' : 'Total'}</span><b>{rs(order.total)}</b></div>
      {creditAfter != null && customer && (
        <p className="creditline">Credit after this order: {rs(creditAfter)} of your {rs(customer.credit_limit)} limit. Stock has been updated.</p>
      )}
      {lines.some(isChanged) && <p className="creditline">Lines marked * changed in this version. The old version stays saved with this order.</p>}
      <div className="cardactions">
        <button type="button" className="rcbtn" onClick={() => setShowReceipt((s) => !s)} aria-expanded={showReceipt}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M6 2h12v20l-3-2-3 2-3-2-3 2V2Z" /><path d="M9 7h6" /><path d="M9 11h6" /></svg>
          {showReceipt ? 'Hide receipt' : 'View receipt'}
        </button>
      </div>
      {showReceipt && <Receipt order={order} customer={customer} time={time} receiptId={receiptId} />}
    </div>
  );
}

const FLOW = [
  { b: 'Message received', p: 'Text, voice note, or a photo of the handwritten list.' },
  { b: 'Extracted and matched', p: 'Local units normalised. Usual items found from past orders.' },
  { b: 'Stock and credit checked', p: 'Shelf stock, prices, and the credit limit are verified.' },
  { b: 'Confirmed', p: 'Order saved, stock reserved, invoice issued.' },
  { b: 'Edits handled', p: 'Only the named lines change; a new invoice version is issued.' },
];

export default function ChatPage() {
  const [store, setStore] = useState(null);
  const [phone, setPhone] = useState(DEFAULT_PHONE);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [stage, setStage] = useState(0);
  const [role, setRole] = useState('owner');
  const [listening, setListening] = useState(false);
  const [rec, setRec] = useState(null); // { phase: 'starting'|'recording'|'error', seconds, error }
  const bodyRef = useRef(null);
  const audioRef = useRef(null);
  const imageRef = useRef(null);
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const streamRef = useRef(null);
  const timerRef = useRef(null);
  const recStartRef = useRef(0);
  const sendOnStopRef = useRef(false);

  useEffect(() => { ensureStore().then((s) => setStore(s)).catch(() => {}); }, []);
  useEffect(() => {
    const s = getSession();
    if (s) {
      setRole(s.role);
      // A customer only ever orders as themselves.
      if (s.role === 'customer' && s.phone) setPhone(s.phone);
    }
  }, []);
  useEffect(() => {
    if (bodyRef.current) bodyRef.current.scrollTop = bodyRef.current.scrollHeight;
  }, [messages, busy]);

  const customers = useMemo(() => {
    const list = (store && store.customers) || [];
    return Array.isArray(list) ? list : Object.values(list);
  }, [store]);
  const customer = customers.find((c) => c.phone === phone) || customers[0] || null;
  const latestOrder = useMemo(() => {
    for (let i = messages.length - 1; i >= 0; i--) if (messages[i].order) return messages[i].order;
    return null;
  }, [messages]);
  const doneSteps = Math.min(stage, FLOW.length);

  async function handleResult(data, sentLabel) {
    const result = (data && data.result) || data || {};
    if (data && data.store) setStore(data.store);
    recordTraceFromResult(result, { phone, via: sentLabel });
    if (result.order) setStage((s) => Math.max(s, result.order.version > 1 ? 5 : 4));
    else setStage((s) => Math.max(s, 3));
    setMessages((m) => [...m, { who: 'shop', text: result.reply || 'Done.', order: result.order || null, time: nowTime() }]);
  }

  async function sendMessage(msgText) {
    const v = (msgText != null ? msgText : text).trim();
    if (!v || busy) return;
    setText('');
    setMessages((m) => [...m, { who: 'customer', text: v, time: nowTime() }]);
    setStage((s) => Math.max(s, 1));
    setBusy(true);
    try {
      const data = await apiCall({ action: 'message', store: loadLocalStore(), phone, message: v });
      await handleResult(data, 'text');
    } catch {
      setMessages((m) => [...m, { who: 'shop', text: 'The shop desk could not be reached just now. Please try again.', time: nowTime() }]);
    } finally { setBusy(false); }
  }

  function fileToBase64(file) {
    return new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(String(r.result).split(',')[1] || '');
      r.onerror = reject;
      r.readAsDataURL(file);
    });
  }

  function fileToDataUrl(file) {
    return new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(String(r.result));
      r.onerror = reject;
      r.readAsDataURL(file);
    });
  }

  async function sendFile(kind, e) {
    const file = e.target.files && e.target.files[0];
    e.target.value = '';
    if (!file || busy) return;
    setStage((s) => Math.max(s, 1));
    setBusy(true);
    try {
      if (kind === 'image') {
        const dataUrl = await fileToDataUrl(file);
        setMessages((m) => [...m, { who: 'customer', text: 'Photo of my list', image: dataUrl, time: nowTime() }]);
        const data = await apiCall({ action: 'image', store: loadLocalStore(), phone, image: dataUrl.split(',')[1] || '', filename: file.name });
        await handleResult(data, kind);
      } else {
        setMessages((m) => [...m, { who: 'customer', text: 'Voice note sent', time: nowTime() }]);
        const b64 = await fileToBase64(file);
        const data = await apiCall({ action: 'audio', store: loadLocalStore(), phone, audio: b64, filename: file.name });
        await handleResult(data, kind);
      }
    } catch {
      setMessages((m) => [...m, { who: 'shop', text: 'That file could not be read. Please try sending it again.', time: nowTime() }]);
    } finally { setBusy(false); }
  }

  function stopStream() {
    if (timerRef.current) { clearInterval(timerRef.current); timerRef.current = null; }
    if (streamRef.current) { streamRef.current.getTracks().forEach((t) => t.stop()); streamRef.current = null; }
  }

  useEffect(() => () => { stopStream(); if (recorderRef.current && recorderRef.current.state !== 'inactive') { try { recorderRef.current.stop(); } catch {} } }, []);

  async function openRecorder() {
    if (busy || rec) return;
    if (typeof window === 'undefined' || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof window.MediaRecorder === 'undefined') {
      setRec({ phase: 'error', seconds: 0, error: 'Voice recording is not supported in this browser. You can upload an audio file instead.' });
      return;
    }
    setRec({ phase: 'starting', seconds: 0, error: null });
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mime = ['audio/webm', 'audio/ogg', 'audio/mp4', ''].find((m) => m === '' || window.MediaRecorder.isTypeSupported(m));
      const mr = new window.MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      recorderRef.current = mr;
      chunksRef.current = [];
      mr.ondataavailable = (ev) => { if (ev.data && ev.data.size) chunksRef.current.push(ev.data); };
      mr.onstop = () => {
        const type = mr.mimeType || mime || 'audio/webm';
        const blob = new Blob(chunksRef.current, { type });
        const shouldSend = sendOnStopRef.current;
        sendOnStopRef.current = false;
        stopStream();
        setRec(null);
        if (shouldSend && blob.size) sendVoice(blob, type);
      };
      mr.start(250);
      recStartRef.current = Date.now();
      setRec({ phase: 'recording', seconds: 0, error: null });
      timerRef.current = setInterval(() => {
        setRec((r) => (r && r.phase === 'recording' ? { ...r, seconds: Math.floor((Date.now() - recStartRef.current) / 1000) } : r));
      }, 500);
    } catch {
      stopStream();
      setRec({ phase: 'error', seconds: 0, error: 'Microphone access was blocked. Please allow the microphone in your browser, or upload an audio file instead.' });
    }
  }

  function finishRecording(send) {
    sendOnStopRef.current = send;
    const mr = recorderRef.current;
    if (mr && mr.state !== 'inactive') { try { mr.stop(); } catch { stopStream(); setRec(null); } }
    else { stopStream(); setRec(null); }
  }

  function closeRecorder() {
    if (rec && rec.phase === 'recording') finishRecording(false);
    else { stopStream(); setRec(null); }
  }

  async function sendVoice(blob, mimeType) {
    setMessages((m) => [...m, { who: 'customer', text: 'Voice note', audioUrl: URL.createObjectURL(blob), time: nowTime() }]);
    setStage((s) => Math.max(s, 1));
    setBusy(true);
    setListening(true);
    try {
      const b64 = await fileToBase64(blob);
      const ext = mimeType.includes('ogg') ? 'ogg' : mimeType.includes('mp4') ? 'm4a' : 'webm';
      const data = await apiCall({ action: 'audio', store: loadLocalStore(), phone, audio: b64, filename: 'voice-note.' + ext });
      await handleResult(data, 'audio');
    } catch {
      setMessages((m) => [...m, { who: 'shop', text: 'That voice note could not be read. Please try again.', time: nowTime() }]);
    } finally { setBusy(false); setListening(false); }
  }

  return (
    <div className="wrap">
      <div className="pagehead rv">
        <h2>Customer Chat</h2>
        <p>What would you like to order? Type your list, record a voice note, or attach a photo of a handwritten list. Urdu, English, and Roman Urdu all work here.</p>
      </div>

      <div className="chatgrid">
        <section className="chat rv" style={{ '--d': '60ms' }}>
          <div className="chat-head">
            <div className="avatar">{initials(customer ? customer.name : 'Tariq Mahmood')}</div>
            <div>
              <h3>{customer ? customer.name : 'Tariq Mahmood'}</h3>
              <p>{phone} · {customer ? (customer.type || 'Household') + ' customer' : 'Household customer'}</p>
            </div>
            <div className="sp" />
            <span className="livechip"><i />WhatsApp connected</span>
          </div>
          <div style={{ padding: '10px 14px', borderBottom: '1px solid var(--line)', display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
            <label htmlFor="custSel" style={{ fontSize: '12px', fontWeight: 800, letterSpacing: '.6px', textTransform: 'uppercase', color: 'var(--g800)' }}>Ordering as</label>
            <select id="custSel" className="custselect" value={phone} disabled={role === 'customer'} onChange={(e) => { setPhone(e.target.value); setMessages([]); setStage(0); }}>
              {customers.length === 0 && <option value={DEFAULT_PHONE}>Tariq Mahmood · +92-300-5550192</option>}
              {customers.map((c) => <option key={c.phone} value={c.phone}>{c.name} · {c.phone}</option>)}
            </select>
            {role === 'customer' && <span style={{ fontSize: 12, fontWeight: 700 }}>Your own account. Your orders and balance are below.</span>}
          </div>

          <div className="chat-body" ref={bodyRef}>
            <div className="daychip">Today</div>
            {messages.length === 0 && (
              <div className="emptybox">
                <h3>What would you like to order?</h3>
                <p>Type your list, record a voice note, or attach a photo of a handwritten list.</p>
                <div className="examplechips">
                  {EXAMPLES.map((ex) => <button key={ex} type="button" onClick={() => sendMessage(ex)}>{ex}</button>)}
                </div>
              </div>
            )}
            {messages.map((m, i) => (
              <div className="msg" key={i}>
                <div className={'bubble ' + (m.who === 'customer' ? 'in' : 'out')}>
                  {m.image && <img className="bubbleimg" src={m.image} alt="Photo of your shopping list" />}
                  {m.audioUrl && <audio className="bubbleaudio" controls src={m.audioUrl} />}
                  {m.text && <p className={m.who === 'customer' ? 'msgtext' : 'botlead'}>{m.text}</p>}
                  {m.order && <OrderCard order={m.order} customer={customer} time={m.time} />}
                  <div className="time">{m.time}</div>
                </div>
              </div>
            ))}
            {listening && (
              <div className="msg"><div className="bubble out"><p className="botlead">Listening to your note…</p></div></div>
            )}
            {busy && <div className="typing" aria-label="Shop is typing"><i /><i /><i /></div>}
          </div>

          <div className="chat-input">
            <button className="ibtn" type="button" title="Photo of your list" aria-label="Photo of your list" onClick={() => imageRef.current && imageRef.current.click()}>
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3Z" /><circle cx="12" cy="13" r="3.5" /></svg>
            </button>
            <input type="text" placeholder="Type your order..." value={text} onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter') sendMessage(); }} aria-label="Type your order" />
            <button className="ibtn" type="button" title="Record a voice note" aria-label="Record a voice note" onClick={openRecorder}>
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" /><path d="M19 10v2a7 7 0 0 1-14 0v-2" /><path d="M12 19v3" /></svg>
            </button>
            <button className="ibtn send" type="button" title="Send" aria-label="Send" onClick={() => sendMessage()}>
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#FFF9EA" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="m22 2-7 20-4-9-9-4Z" /><path d="M22 2 11 13" /></svg>
            </button>
            <input ref={audioRef} type="file" accept="audio/*" hidden onChange={(e) => sendFile('audio', e)} />
            <input ref={imageRef} type="file" accept="image/*" hidden onChange={(e) => sendFile('image', e)} />
          </div>
          <div className="underinput">One clear question at a time. We never guess on prices.</div>
        </section>

        <aside className="rail">
          <div className="railsec rv" style={{ '--d': '120ms' }}>
            <h3><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#166534" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M22 12h-4l-3 9L9 3l-3 9H2" /></svg>Live order summary</h3>
            <p className="sub">{latestOrder ? latestOrder.id + ' · ' : ''}{customer ? customer.name : 'Tariq Mahmood'} · updates as the chat moves</p>
            {FLOW.map((f, i) => (
              <div key={f.b} className={'flowstep' + (i < doneSteps ? ' done' : '')}>
                <span className="fd">{i + 1}</span>
                <div><b>{f.b}</b><p>{f.p}</p></div>
              </div>
            ))}
            <div className="railtotal"><span>Order total</span><b>{latestOrder ? rs(latestOrder.total) : 'Rs 0'}</b></div>
          </div>

          <div className="railsec rv" style={{ '--d': '180ms' }}>
            <h3><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#166534" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 3.6-6.5 8-6.5s8 2.5 8 6.5" /></svg>Customer memory</h3>
            <p className="sub">What the shop remembers about {customer ? customer.name.split(' ')[0] : 'this customer'}</p>
            {customer ? (
              <>
                <div className="kv"><span>Credit balance</span><b>{rs(customer.credit_balance)}</b></div>
                <div className="kv"><span>Credit limit</span><b>{rs(customer.credit_limit)}</b></div>
                <div className="kv" style={{ display: 'block' }}>
                  <span>Credit used</span>
                  <div className="meter" style={{ marginTop: '8px' }}><i style={{ width: Math.min(100, customer.credit_limit ? (customer.credit_balance / customer.credit_limit) * 100 : 0) + '%' }} /></div>
                </div>
                {customer.last_order && <div className="kv"><span>Last order</span><b>{customer.last_order.days_ago} days ago · {(customer.last_order.lines || []).length} items</b></div>}
              </>
            ) : <p className="sub">Loading customer memory.</p>}
          </div>
        </aside>
      </div>

      {rec && (
        <div className="voice-overlay" role="dialog" aria-modal="true" aria-label="Voice recording">
          <div className="voice-sheet">
            {rec.phase === 'error' ? (
              <>
                <h3 className="voice-title">Voice note</h3>
                <p className="voice-error">{rec.error}</p>
                <div className="voice-actions">
                  <button type="button" className="voice-btn ghost" onClick={() => { setRec(null); if (audioRef.current) audioRef.current.click(); }}>Upload an audio file</button>
                  <button type="button" className="voice-btn primary" onClick={() => setRec(null)}>Close</button>
                </div>
              </>
            ) : (
              <>
                <div className={'voice-ring' + (rec.phase === 'recording' ? ' live' : '')}>
                  <svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#FFF9EA" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" /><path d="M19 10v2a7 7 0 0 1-14 0v-2" /><path d="M12 19v3" /></svg>
                </div>
                <h3 className="voice-title">{rec.phase === 'recording' ? 'Recording…' : 'Starting microphone…'}</h3>
                <div className="voice-timer">{String(Math.floor(rec.seconds / 60)).padStart(2, '0')}:{String(rec.seconds % 60).padStart(2, '0')}</div>
                <p className="voice-hint">Speak your order in Roman Urdu or English. For example: “2 kg chawal, dedh dozen anday”.</p>
                <div className="voice-actions">
                  <button type="button" className="voice-btn ghost" onClick={closeRecorder}>Cancel</button>
                  <button type="button" className="voice-btn primary" disabled={rec.phase !== 'recording'} onClick={() => finishRecording(true)}>Stop and send</button>
                </div>
                <button type="button" className="voice-upload" onClick={() => { closeRecorder(); if (audioRef.current) audioRef.current.click(); }}>Or upload an audio file instead</button>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
