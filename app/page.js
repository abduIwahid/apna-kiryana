import Link from 'next/link';

export default function LandingPage() {
  return (
    <main>
      <iframe className="landingframe" src="/landing/index.html" title="Apna Kiryana" />
      <div className="landingcta">
        <Link className="signin" href="/login">Owner sign in</Link>
        <Link className="chatgo" href="/chat">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M21 11.5a8.4 8.4 0 0 1-8.5 8.4c-1.5 0-3-.4-4.2-1.1L3 20l1.3-5.1A8.4 8.4 0 1 1 21 11.5Z" /></svg>
          Order on WhatsApp chat
        </Link>
      </div>
    </main>
  );
}
