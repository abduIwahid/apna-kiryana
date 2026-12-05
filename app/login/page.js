'use client';
import { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { LogoMark } from '../Shell';
import { setSession, homeFor } from '../../lib/roles';

const PhoneIcon = () => (<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.13.96.36 1.9.7 2.8a2 2 0 0 1-.45 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.45c.9.34 1.84.57 2.8.7A2 2 0 0 1 22 16.9z" /></svg>);
const LockIcon = () => (<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" /><path d="M7 11V7a5 5 0 0 1 10 0v4" /></svg>);

export default function LoginPage() {
  const router = useRouter();
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  function submit(e) {
    e.preventDefault();
    if (!phone.trim() || !password) { setError('Please fill in every field so we can open your shop.'); return; }
    setSession({ phone: phone.trim(), role: 'owner', name: 'Shop Owner' });
    router.push('/dashboard');
  }

  function enterAs(role, demoPhone, name) {
    setSession({ phone: demoPhone, role, name });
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
          <h2>Welcome back</h2>
          <p className="sub">Sign in to run your shop.</p>
          <form onSubmit={submit}>
            <div className="field">
              <label htmlFor="phone">Phone number</label>
              <div className="input"><span className="ic"><PhoneIcon /></span>
                <input id="phone" type="tel" autoComplete="tel" placeholder="0300 1234567" value={phone} onChange={(e) => setPhone(e.target.value)} />
              </div>
            </div>
            <div className="field">
              <label htmlFor="password">Password</label>
              <div className="input"><span className="ic"><LockIcon /></span>
                <input id="password" type="password" autoComplete="current-password" placeholder="Your password" value={password} onChange={(e) => setPassword(e.target.value)} />
              </div>
            </div>
            <button type="submit" className="btn-primary">Sign in
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#FFF9EA" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12h14" /><path d="m13 6 6 6-6 6" /></svg>
            </button>
            {error && <div className="autherr">{error}</div>}
            <div className="hintchip">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#B45309" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ flex: 'none' }}><circle cx="7.5" cy="15.5" r="4.5" /><path d="m11 12 9.5-9.5" /><path d="M16 8l3 3" /><path d="M19 5l2.5 2.5" /></svg>
              <p>Demo shop: <span>0300 1234567 / kiryana123</span></p>
            </div>
            <div style={{ marginTop: 16 }}>
              <p style={{ fontSize: 12, fontWeight: 800, letterSpacing: '.05em', textTransform: 'uppercase', color: 'var(--muted, #7C7462)', marginBottom: 8 }}>Or explore with a demo profile</p>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                <button type="button" onClick={() => enterAs('owner', '0300 1234567', 'Shop Owner')}
                  style={{ flex: 1, minHeight: 44, borderRadius: 12, border: '1.5px solid var(--line, #E3D9BE)', background: '#0E4527', color: '#FFF9EA', fontWeight: 800, cursor: 'pointer' }}>Owner</button>
                <button type="button" onClick={() => enterAs('staff', '0300 7654321', 'Counter Staff')}
                  style={{ flex: 1, minHeight: 44, borderRadius: 12, border: '1.5px solid var(--line, #E3D9BE)', background: '#fff', color: 'var(--g800, #0E4527)', fontWeight: 800, cursor: 'pointer' }}>Staff</button>
                <button type="button" onClick={() => enterAs('customer', '+92-300-5550192', 'Tariq Mahmood')}
                  style={{ flex: 1, minHeight: 44, borderRadius: 12, border: '1.5px solid var(--line, #E3D9BE)', background: '#fff', color: 'var(--g800, #0E4527)', fontWeight: 800, cursor: 'pointer' }}>Customer</button>
              </div>
              <p style={{ fontSize: 12, fontWeight: 600, marginTop: 8 }}>Each profile sees only its own part of the shop. The owner sees everything.</p>
            </div>
            <div className="altrow">New to Apna Kiryana? <Link href="/signup">Create your shop</Link></div>
          </form>
        </div>
      </div>
    </main>
  );
}
