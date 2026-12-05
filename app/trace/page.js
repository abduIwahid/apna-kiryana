'use client';
import './trace.css';
import { useEffect, useMemo, useState } from 'react';
import { ensureStore, loadTraces } from '../../lib/store.js';
import { initReveals } from '../../lib/reveal.js';

const digits = (p) => String(p || '').replace(/\D/g, '');
const fmtTime = (t) => {
  if (!t) return '';
  const d = new Date(typeof t === 'number' && t < 1e12 ? t * 1000 : t);
  return isNaN(d.getTime()) ? '' : d.toLocaleTimeString('en-PK', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
};

function TraceBlock({ trace, store, openKey, setOpenKey, idx }) {
  const cust = trace.phone && store
    ? (store.customers[digits(trace.phone)] || store.customers[trace.phone])
    : null;
  const models = trace.models ? Object.entries(trace.models) : [];
  const tokens = trace.tokens || {};
  const steps = trace.steps || [];
  return (
    <div style={{ marginBottom: 40 }}>
      <div className="sum rv in">
        <div className="sumcard"><div><label>Customer</label><b>{cust ? cust.name : (trace.phone || trace.kind || 'Message ' + (idx + 1))}</b><small>{trace.kind ? 'Kind: ' + trace.kind : (trace.phone || '')}</small></div></div>
        <div className="sumcard"><div><label>Models</label><b>{models.length ? models.map(([, v]) => v).join(', ') : 'Code pipeline'}</b><small>{models.map(([k]) => k).join(', ')}</small></div></div>
        <div className="sumcard"><div><label>Tokens</label><b>{tokens.total != null ? tokens.total : '-'}</b><small>Prompt {tokens.prompt != null ? tokens.prompt : '-'} · Completion {tokens.completion != null ? tokens.completion : '-'}</small></div></div>
        <div className="sumcard"><div><label>Steps</label><b>{steps.length}</b><small>{trace.reply ? 'Reply sent' : 'Pipeline steps'}</small></div></div>
      </div>

      {(trace.flags || []).length > 0 && (
        <div className="flags" style={{ margin: '14px 0' }}>
          {(trace.flags || []).map((f, i) => (
            <span className="flag" key={i}>{typeof f === 'string' ? f : f.flag}{f && f.detail ? ' · ' + f.detail : ''}</span>
          ))}
        </div>
      )}

      <div className="timeline in">
        {steps.map((s, i) => {
          const key = idx + '-' + i;
          const open = openKey === key;
          const data = s.json !== undefined ? s.json : (s.data !== undefined ? s.data : (s.detail && typeof s.detail === 'object' ? s.detail : null));
          return (
            <div className={'tstep rv in' + (open ? ' open' : '')} key={i}>
              <div className="tdot"><span className="ring"></span></div>
              <div className="tbody">
                <div className="thead" onClick={() => setOpenKey(open ? '' : key)} style={{ cursor: 'pointer', minHeight: 44 }}>
                  <b>{i + 1} · {s.step || s.name || 'Step'}</b>
                  {s.t != null && <span className="tm">{fmtTime(s.t)}</span>}
                  {data != null && <span className="chev">▾</span>}
                </div>
                {s.detail != null && typeof s.detail !== 'object' && <p className="tdesc">{String(s.detail)}</p>}
                {data != null && (
                  <div className="jsonwrap"><div className="json"><pre>{JSON.stringify(data, null, 2)}</pre></div></div>
                )}
              </div>
            </div>
          );
        })}
      </div>
      {trace.reply && <p style={{ fontWeight: 600, marginTop: 10 }}>Reply: {trace.reply}</p>}
    </div>
  );
}

export default function TracePage() {
  const [store, setStore] = useState(null);
  const [local, setLocal] = useState([]);
  const [openKey, setOpenKey] = useState('');

  useEffect(() => {
    (async () => {
      setStore(await ensureStore());
      try { setLocal(loadTraces() || []); } catch (e) { setLocal([]); }
    })();
  }, []);
  useEffect(() => { if (store) initReveals(); }, [store]);

  const traces = useMemo(() => {
    const all = [...(local || []), ...((store && store.traces) || [])];
    const ts = (t) => t.ts || t.time || t.t || (t.steps && t.steps[0] && t.steps[0].t) || 0;
    return all.slice().sort((a, b) => ts(b) - ts(a));
  }, [local, store]);

  if (!store) return <div className="wrap"><p style={{ padding: '120px 24px', textAlign: 'center', fontWeight: 700 }}>Loading traces...</p></div>;

  return (
    <div className="wrap">
      <div className="pagehead rv">
        <h2>How this message was handled</h2>
        <p>Every step, the extracted order, the checks, and the flags, in order. Tap any step to see its data.</p>
      </div>

      {traces.length === 0 && (
        <div className="rv in" style={{ textAlign: 'center', padding: '40px 0' }}>
          <p style={{ fontWeight: 700, fontSize: 18 }}>Send a message in Chat and its full trace will appear here.</p>
          <a href="/chat" style={{ display: 'inline-flex', alignItems: 'center', minHeight: 44, marginTop: 16, padding: '0 22px', borderRadius: 999, background: '#166534', color: '#FFF9EA', fontWeight: 800, textDecoration: 'none' }}>Go to Chat</a>
        </div>
      )}

      {traces.map((t, i) => (
        <TraceBlock key={i} trace={t} store={store} idx={i} openKey={openKey} setOpenKey={setOpenKey} />
      ))}
    </div>
  );
}
