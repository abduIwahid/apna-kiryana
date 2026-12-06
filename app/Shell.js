'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { initReveals } from '../lib/reveal';
import { getRole, canAccess, roleLabel, homeFor } from '../lib/roles';

export const LogoMark = ({ size = 26 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="#0A3320" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M4 7 5.5 3h13L20 7" /><path d="M4 7h16v3a2.7 2.7 0 0 1-5.4 0A2.7 2.7 0 0 1 9.2 10 2.7 2.7 0 0 1 4 10V7Z" /><path d="M5.5 12.5V21h13v-8.5" /><path d="M9.5 21v-5h5v5" />
  </svg>
);

const LINKS = [
  { href: '/dashboard', label: 'Dashboard' },
  { href: '/counter', label: 'Counter' },
  { href: '/chat', label: 'Chat' },
  { href: '/customers', label: 'Customers' },
  { href: '/products', label: 'Products' },
  { href: '/trace', label: 'Trace' },
  { href: '/admin', label: 'Admin' },
];

const HIDDEN = ['/', '/login', '/signup'];

export default function Shell({ children }) {
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [away, setAway] = useState(false);
  const [role, setRole] = useState(null);

  useEffect(() => {
    setRole(getRole());
  }, [pathname]);

  useEffect(() => {
    setOpen(false);
    setAway(false);
    const t = setTimeout(() => setAway(true), 60);
    const undo = initReveals();
    return () => { clearTimeout(t); undo(); };
  }, [pathname]);

  const hidden = HIDDEN.includes(pathname);
  const blocked = !hidden && role !== null && !canAccess(role, pathname);
  // Fail closed: until the session role is known, show only what a
  // guest customer may see. A guest is never shown owner links.
  const effectiveRole = role || 'customer';
  const visibleLinks = LINKS.filter((l) => canAccess(effectiveRole, l.href));
  const areaFor = (p) => (p === '/admin' || p === '/trace' ? 'the shop owner' : 'the shop team (Owner or Staff)');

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
              <Link className="brand" href="/">
                <span className="logo"><LogoMark /></span>
                <span><h1>Apna Kiryana</h1><p>Smart Order Desk</p></span>
              </Link>
              <button className="menubtn" aria-label="Menu" aria-expanded={open} onClick={() => setOpen(!open)}>
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
              </button>
              <div className={open ? 'links open' : 'links'}>
                {visibleLinks.map((l) => (
                  <Link key={l.href} href={l.href} className={pathname === l.href ? 'active' : ''}>{l.label}</Link>
                ))}
                <span className="livepill"><i />LIVE</span>
                {role !== null && (
                  <span style={{ fontSize: 11, fontWeight: 800, letterSpacing: '.06em', textTransform: 'uppercase', color: 'var(--g800, #0E4527)', background: '#FFF3D6', border: '1.5px solid var(--line, #E3D9BE)', borderRadius: 999, padding: '5px 10px' }}>
                    {roleLabel(role)}
                  </span>
                )}
                {canAccess(effectiveRole, '/profile') && (
                  <Link href="/profile" className="ownerlink" aria-label="Owner profile" style={{ background: 'var(--amber)' }}>AK</Link>
                )}
              </div>
            </div>
            <div className="bar" />
          </nav>
        </>
      )}
      {blocked ? (
        <main>
          <div style={{ maxWidth: 560, margin: '0 auto', padding: '110px 24px 60px', textAlign: 'center' }}>
            <span className="logo" style={{ width: 54, height: 54, borderRadius: 16, display: 'inline-grid', placeItems: 'center', background: '#FFF3D6', border: '1.5px solid var(--line, #E3D9BE)' }}><LogoMark size={28} /></span>
            <h2 style={{ marginTop: 18, fontSize: 30, color: 'var(--g900, #0A3320)' }}>Access restricted</h2>
            <p style={{ marginTop: 10, fontWeight: 600, lineHeight: 1.55 }}>
              This part of Apna Kiryana is for {areaFor(pathname)} only. You are signed in
              as {roleLabel(role)}, so this area stays locked for your profile.
            </p>
            <button className="btn-primary" style={{ marginTop: 22, minHeight: 48, padding: '0 22px' }}
              onClick={() => router.push(homeFor(role))}>
              Go to your area
            </button>
            <p style={{ marginTop: 14, fontSize: 13, fontWeight: 600 }}>
              Wrong profile? <Link href="/login" style={{ color: 'var(--g700, #166534)', fontWeight: 800 }}>Sign in again</Link>
            </p>
          </div>
        </main>
      ) : children}
      {!hidden && <footer className="sitefoot">Apna Kiryana. Kiryana and wholesale, run from one dashboard. Built by Team AXIONS for HackSphere 2026, Round 2.</footer>}
    </>
  );
}
