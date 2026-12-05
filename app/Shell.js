'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { initReveals } from '../lib/reveal';

export const LogoMark = ({ size = 26 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="#0A3320" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M4 7 5.5 3h13L20 7" /><path d="M4 7h16v3a2.7 2.7 0 0 1-5.4 0A2.7 2.7 0 0 1 9.2 10 2.7 2.7 0 0 1 4 10V7Z" /><path d="M5.5 12.5V21h13v-8.5" /><path d="M9.5 21v-5h5v5" />
  </svg>
);

const LINKS = [
  { href: '/dashboard', label: 'Dashboard' },
  { href: '/chat', label: 'Chat' },
  { href: '/customers', label: 'Customers' },
  { href: '/products', label: 'Products' },
  { href: '/trace', label: 'Trace' },
  { href: '/admin', label: 'Admin' },
];

const HIDDEN = ['/', '/login', '/signup'];

export default function Shell({ children }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [away, setAway] = useState(false);

  useEffect(() => {
    setOpen(false);
    setAway(false);
    const t = setTimeout(() => setAway(true), 60);
    const undo = initReveals();
    return () => { clearTimeout(t); undo(); };
  }, [pathname]);

  const hidden = HIDDEN.includes(pathname);

  return (
    <>
      <div className={away ? 'veil away' : 'veil'} aria-hidden="true">
        <div className="vbrand"><span className="vlogo"><LogoMark /></span>Apna Kiryana</div>
      </div>
      {!hidden && (
        <>
          <div className="bg" aria-hidden="true"><img src="/market.jpg" alt="" /><div className="shade" /><div className="dots" /></div>
          <nav className="shellnav">
            <div className="nav-in">
              <Link className="brand" href="/dashboard">
                <span className="logo"><LogoMark /></span>
                <span><h1>Apna Kiryana</h1><p>Smart Order Desk</p></span>
              </Link>
              <button className="menubtn" aria-label="Menu" aria-expanded={open} onClick={() => setOpen(!open)}>
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
              </button>
              <div className={open ? 'links open' : 'links'}>
                {LINKS.map((l) => (
                  <Link key={l.href} href={l.href} className={pathname === l.href ? 'active' : ''}>{l.label}</Link>
                ))}
                <span className="livepill"><i />LIVE</span>
                <Link href="/profile" className="ownerlink" aria-label="Owner profile" style={{ background: 'var(--amber)' }}>AK</Link>
              </div>
            </div>
            <div className="bar" />
          </nav>
        </>
      )}
      {children}
      {!hidden && <footer className="sitefoot">Apna Kiryana. Kiryana and wholesale, run from one dashboard. Built by Team AXIONS for HackSphere 2026, Round 2.</footer>}
    </>
  );
}
