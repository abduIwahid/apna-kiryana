// Role-based access for Apna Kiryana (demo-grade, real enforcement in
// the UI and in api/run.py). Session lives in localStorage 'ak-session'
// as JSON {phone, role, name}; a legacy plain-string session (just a
// phone) is treated as the Owner, so the original demo login keeps
// working exactly as before.
export const ROLES = {
  owner: { id: 'owner', label: 'Owner', home: '/dashboard' },
  staff: { id: 'staff', label: 'Staff', home: '/dashboard' },
  customer: { id: 'customer', label: 'Customer', home: '/chat' },
};

// Pages each role may open. Anything not listed is restricted.
export const ACCESS = {
  owner: ['/dashboard', '/chat', '/customers', '/products', '/trace', '/admin', '/profile'],
  staff: ['/dashboard', '/chat', '/customers', '/products', '/profile'],
  customer: ['/chat'],
};

export function getSession() {
  try {
    const raw = localStorage.getItem('ak-session');
    if (!raw) return null;
    try {
      const s = JSON.parse(raw);
      if (s && typeof s === 'object') {
        return { phone: s.phone || '', name: s.name || '', role: ROLES[s.role] ? s.role : 'owner' };
      }
    } catch {}
    // Legacy plain phone string = the original demo login = Owner.
    return { phone: raw, name: '', role: 'owner' };
  } catch { return null; }
}

export function setSession({ phone, role, name }) {
  try {
    localStorage.setItem('ak-session', JSON.stringify({ phone: phone || '', role: role || 'owner', name: name || '' }));
  } catch {}
}

export function getRole() {
  const s = getSession();
  return s ? s.role : 'owner';
}

export function canAccess(role, path) {
  const list = ACCESS[role] || ACCESS.owner;
  return list.includes(path);
}

export function homeFor(role) {
  return (ROLES[role] || ROLES.owner).home;
}

export function roleLabel(role) {
  return (ROLES[role] || ROLES.owner).label;
}
