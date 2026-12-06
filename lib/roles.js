// Role-based access for Apna Kiryana (demo-grade, real enforcement in
// the UI and in api/run.py). Session lives in localStorage 'ak-session'
// as JSON {phone, role, name}.
//
// LEAST PRIVILEGE: no session, or a session with no role, is a GUEST
// CUSTOMER — never the Owner. The Owner role is granted only by the
// explicit sign-in on /login (the form or the Owner demo entry). A
// legacy plain-string session (just a phone, written before roles
// existed) carries no role, so it is also treated as a guest customer
// until the user signs in again.
export const ROLES = {
  owner: { id: 'owner', label: 'Owner', home: '/dashboard' },
  staff: { id: 'staff', label: 'Staff', home: '/dashboard' },
  customer: { id: 'customer', label: 'Customer', home: '/chat' },
};

// The guest identity used by the landing page's "Order on WhatsApp
// chat" entry: the same customer as the Customer demo login, so the
// judged practice flow in chat runs exactly as before.
export const GUEST_CUSTOMER = { phone: '+92-300-5550192', role: 'customer', name: 'Tariq Mahmood' };

// Pages each role may open. Anything not listed is restricted.
export const ACCESS = {
  owner: ['/dashboard', '/counter', '/chat', '/customers', '/products', '/trace', '/admin', '/profile'],
  staff: ['/dashboard', '/counter', '/chat', '/customers', '/products', '/profile'],
  customer: ['/chat'],
};

export function getSession() {
  try {
    const raw = localStorage.getItem('ak-session');
    if (!raw) return null;
    try {
      const s = JSON.parse(raw);
      if (s && typeof s === 'object') {
        return { phone: s.phone || '', name: s.name || '', role: ROLES[s.role] ? s.role : 'customer' };
      }
    } catch {}
    // Legacy plain phone string: no role recorded = guest customer.
    return { phone: raw, name: '', role: 'customer' };
  } catch { return null; }
}

export function setSession({ phone, role, name }) {
  try {
    localStorage.setItem('ak-session', JSON.stringify({ phone: phone || '', role: ROLES[role] ? role : 'customer', name: name || '' }));
  } catch {}
}

export function getRole() {
  const s = getSession();
  return s ? s.role : 'customer';
}

export function canAccess(role, path) {
  const list = ACCESS[role] || ACCESS.customer;
  return list.includes(path);
}

export function homeFor(role) {
  return (ROLES[role] || ROLES.customer).home;
}

export function roleLabel(role) {
  return (ROLES[role] || ROLES.customer).label;
}
