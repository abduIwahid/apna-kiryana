'use client';
import './profile.css';
import { useEffect, useState } from 'react';
import { initReveals } from '../../lib/reveal.js';
import { apiCall, ensureStore, loadLocalStore } from '../../lib/store.js';

const DEFAULTS = { shop: 'Apna Kiryana', owner: 'Abdul Wahid', city: 'Attock', phone: '+92 300 1234567', hours: '8 AM to 10 PM', payProvider: 'Raast', payHandle: '' };
const initials = (n) => (n || '?').split(' ').map((w) => w[0]).slice(0, 2).join('').toUpperCase();

const CONNECTIONS = [
  ['Supabase', 'Customer, order, and stock records', 'Connected'],
  ['Groq', 'Voice, photo, and text understanding', 'Connected'],
  ['WhatsApp', 'Customer messages arrive through the webhook project', 'Via webhook project'],
];

export default function ProfilePage() {
  const [form, setForm] = useState(DEFAULTS);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    try {
      const raw = localStorage.getItem('ak-shop');
      if (raw) setForm({ ...DEFAULTS, ...JSON.parse(raw) });
    } catch (e) { /* defaults stand */ }
    // The counter reads the payment ID from the shared store settings;
    // if the owner saved one there, it wins over the local copy.
    ensureStore().then((s) => {
      if (s && s.settings && (s.settings.payment_handle || s.settings.payment_provider)) {
        setForm((f) => ({ ...f, payProvider: s.settings.payment_provider || f.payProvider, payHandle: s.settings.payment_handle || f.payHandle }));
      }
    }).catch(() => {});
    initReveals();
  }, []);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const save = async () => {
    try { localStorage.setItem('ak-shop', JSON.stringify(form)); } catch (e) { /* storage unavailable */ }
    // Persist the payment ID into the shared store settings so the
    // Counter Billing QR uses the same value everywhere.
    try {
      await apiCall({ action: 'settings_update', store: loadLocalStore(), payment_provider: form.payProvider, payment_handle: form.payHandle });
    } catch (e) { /* the local copy above still stands */ }
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  const signOut = () => {
    try { localStorage.removeItem('ak-session'); } catch (e) { /* ignore */ }
    window.location.href = '/login';
  };

  return (
    <div className="wrap">
      <div className="pagehead rv">
        <h2>Profile and Settings</h2>
        <p>Your shop, your number, your rules. Everything the order desk runs on.</p>
      </div>

      <div className="grid">
        <div className="colstack">
          <section className="owner rv">
            <div className="bigavatar">{initials(form.owner)}</div>
            <h4>{form.owner}</h4>
            <div className="role">Shop Owner</div>
            <p className="meta">{form.shop} · {form.city}<br />Running the counter since 2024</p>
            <span className="badge"><i></i>Shop open · taking orders</span>
          </section>

          <section className="sec rv">
            <h3>Connections</h3>
            <p className="sub">The services this desk runs on. Status only, keys never appear here.</p>
            {CONNECTIONS.map(([name, desc, status]) => (
              <div className="switchrow" key={name}>
                <div className="tx"><b>{name}</b><p>{desc}</p></div>
                <span className="conn"><i style={{ display: 'inline-block', width: 8, height: 8, borderRadius: '50%', background: '#1E7A46', marginRight: 6 }}></i>{status}</span>
              </div>
            ))}
          </section>

          <section className="sec rv">
            <h3>Plan and limits</h3>
            <p className="sub">Demo plan for HackSphere. Usage resets every morning.</p>
            <div className="limit"><div className="lr">Orders today <span>of 200</span></div><div className="meter"><i style={{ width: '9%' }}></i></div></div>
            <div className="limit"><div className="lr">AI messages read <span>of 500</span></div><div className="meter"><i style={{ width: '13%' }}></i></div></div>
            <div className="limit"><div className="lr">WhatsApp recipients <span>5 connected numbers</span></div><div className="meter"><i style={{ width: '100%' }}></i></div></div>
            <p className="micro">Limits are guardrails, not walls. The desk warns you before anything is blocked.</p>
          </section>
        </div>

        <div className="colstack">
          <section className="sec rv">
            <h3>Shop settings</h3>
            <p className="sub">These details appear on every invoice your customers receive.</p>
            <div className="srow"><label>Shop name</label><div className="inp"><input value={form.shop} onChange={set('shop')} /></div></div>
            <div className="srow"><label>Your name</label><div className="inp"><input value={form.owner} onChange={set('owner')} /></div></div>
            <div className="srow"><label>City</label><div className="inp"><input value={form.city} onChange={set('city')} /></div></div>
            <div className="srow"><label>Shop hours</label><div className="inp"><input value={form.hours} onChange={set('hours')} /></div></div>
            <div className="srow"><label>WhatsApp number</label><div className="inp"><input value={form.phone} onChange={set('phone')} /></div></div>
            <div className="srow"><label>Payment provider</label><div className="inp">
              <select value={form.payProvider} onChange={set('payProvider')} style={{ border: 'none', background: 'transparent', font: 'inherit', color: 'var(--ink)', outline: 'none', flex: 1, minWidth: 0 }}>
                <option value="Raast">Raast</option>
                <option value="JazzCash">JazzCash</option>
                <option value="Easypaisa">Easypaisa</option>
              </select>
            </div></div>
            <div className="srow"><label>Payment ID</label><div className="inp"><input value={form.payHandle} onChange={set('payHandle')} placeholder="e.g. 0300 1234567 or your Raast IBAN" /></div></div>
            <p className="micro" style={{ marginTop: 10 }}>This is your shop payment ID for Counter Billing. The counter puts it in a QR with the exact bill amount so the customer can pay you directly. It is your payment ID shown as text in the code, not a bank connection, and no money moves through Apna Kiryana.</p>
          </section>

          <section className="sec rv">
            <h3>Notifications</h3>
            <p className="sub">Choose what reaches your phone while the shop runs itself.</p>
            <div className="switchrow"><div className="tx"><b>New order alerts</b><p>A ping the moment a new order is confirmed.</p></div><label className="sw"><input type="checkbox" defaultChecked /><span className="tr"></span></label></div>
            <div className="switchrow"><div className="tx"><b>Decisions that need me</b><p>Large credit requests and price disputes, straight to the queue.</p></div><label className="sw"><input type="checkbox" defaultChecked /><span className="tr"></span></label></div>
            <div className="switchrow"><div className="tx"><b>Low stock alerts</b><p>When a shelf item runs low or finishes.</p></div><label className="sw"><input type="checkbox" defaultChecked /><span className="tr"></span></label></div>
            <div className="switchrow"><div className="tx"><b>Daily summary</b><p>Sales, credit, and stock movement at closing time.</p></div><label className="sw"><input type="checkbox" /><span className="tr"></span></label></div>
          </section>

          <section className="sec rv">
            <button className="btn btn-save" style={{ minHeight: 44 }} onClick={save}>{saved ? 'Saved' : 'Save settings'}</button>
            <p className="micro">Your customers, stock, and credit records stay private to your shop.</p>
            <div style={{ display: 'flex', justifyContent: 'center', marginTop: 14 }}>
              <button className="btn btn-out" style={{ minHeight: 44 }} onClick={signOut}>Sign out</button>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
