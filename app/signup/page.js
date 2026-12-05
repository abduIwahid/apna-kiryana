'use client';
import { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { LogoMark } from '../Shell';
import { setSession, homeFor } from '../../lib/roles';

const I = ({ d, extra }) => (<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{d}{extra}</svg>);
const ShopIcon = () => (<I d={<><path d="M4 7 5.5 3h13L20 7" /><path d="M4 7h16v3a2.7 2.7 0 0 1-5.4 0A2.7 2.7 0 0 1 9.2 10 2.7 2.7 0 0 1 4 10V7Z" /><path d="M5.5 12.5V21h13v-8.5" /><path d="M9.5 21v-5h5v5" /></>} />);
const UserIcon = () => (<I d={<><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2" /></>} extra={<circle cx="12" cy="7" r="4" />} />);
const PhoneIcon = () => (<I d={<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.13.96.36 1.9.7 2.8a2 2 0 0 1-.45 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.45c.9.34 1.84.57 2.8.7A2 2 0 0 1 22 16.9z" />} />);
const LockIcon = () => (<I d={<><rect x="3" y="11" width="18" height="11" rx="2" /><path d="M7 11V7a5 5 0 0 1 10 0v4" /></>} />);
const PinIcon = () => (<I d={<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z" />} extra={<circle cx="12" cy="10" r="3" />} />);

const FIELDS = [
  { key: 'shop', label: 'Shop name', icon: <ShopIcon />, placeholder: 'e.g. Mahmood Kiryana Store', auto: 'organization' },
  { key: 'name', label: 'Your name', icon: <UserIcon />, placeholder: 'Your full name', auto: 'name' },
  { key: 'phone', label: 'Phone number', icon: <PhoneIcon />, placeholder: '03XX XXXXXXX', auto: 'tel', type: 'tel' },
  { key: 'city', label: 'City', icon: <PinIcon />, placeholder: 'Your city', auto: 'address-level2' },
  { key: 'password', label: 'Create a password', icon: <LockIcon />, placeholder: 'Choose a password', auto: 'new-password', type: 'password' },
];

export default function SignupPage() {
  const router = useRouter();
  const [vals, setVals] = useState({ shop: '', name: '', phone: '', city: '', password: '' });
  const [role, setRole] = useState('customer');
  const [error, setError] = useState('');
  const set = (k) => (e) => setVals((v) => ({ ...v, [k]: e.target.value }));

  function submit(e) {
    e.preventDefault();
    if (Object.values(vals).some((v) => !v.trim())) { setError('Please fill in every field so we can open your shop.'); return; }
    setSession({ phone: vals.phone.trim(), role, name: vals.name.trim() });
    router.push(homeFor(role));
  }

  return (
    <main className="authpage">
      <div className="authband">
        <img src="/market.jpg" alt="" />
        <div className="shade" />
        <div className="inner">
          <span className="logo" style={{ width: 50, height: 50, borderRadius: 14 }}><LogoMark size={27} /></span>
          <h1>Apna Kiryana</h1>
          <p>Smart Order Desk</p>
        </div>
        <div className="bar" />
      </div>
      <div className="formwrap">
        <div className="authcard rv">
          <h2>Register your shop</h2>
          <p className="sub">Two minutes, and your counter is open.</p>
          <form onSubmit={submit}>
            {FIELDS.map((f) => (
              <div className="field" key={f.key}>
                <label htmlFor={f.key}>{f.label}</label>
                <div className="input"><span className="ic">{f.icon}</span>
                  <input id={f.key} type={f.type || 'text'} autoComplete={f.auto} placeholder={f.placeholder} value={vals[f.key]} onChange={set(f.key)} />
                </div>
              </div>
            ))}
            <div className="field">
              <label>I am joining as</label>
              <div style={{ display: 'flex', gap: 8 }}>
                {[['customer', 'Customer'], ['staff', 'Staff'], ['owner', 'Owner']].map(([id, label]) => (
                  <button key={id} type="button" onClick={() => setRole(id)} aria-pressed={role === id}
                    style={{ flex: 1, minHeight: 44, borderRadius: 12, cursor: 'pointer', fontWeight: 800,
                      border: '1.5px solid var(--line, #E3D9BE)',
                      background: role === id ? '#0E4527' : '#fff',
                      color: role === id ? '#FFF9EA' : 'var(--g800, #0E4527)' }}>{label}</button>
                ))}
              </div>
              <p style={{ fontSize: 12, fontWeight: 600, marginTop: 6 }}>Customers can order in chat. Staff run the counter. Owners see and control everything.</p>
            </div>
            <button type="submit" className="btn-primary">Create my shop
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#FFF9EA" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12h14" /><path d="m13 6 6 6-6 6" /></svg>
            </button>
            {error && <div className="autherr">{error}</div>}
            <p className="terms">Your customers, stock, and credit records stay private to your shop.</p>
            <div className="altrow">Already registered? <Link href="/login">Sign in</Link></div>
          </form>
        </div>
      </div>
    </main>
  );
}
