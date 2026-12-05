// Shared reveal-on-scroll: .rv elements settle in with a stagger
// via the --d custom property, matching the approved previews.
export function initReveals(root) {
  if (typeof window === 'undefined') return () => {};
  const scope = root || document;
  const els = scope.querySelectorAll('.rv:not(.in)');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduced || !('IntersectionObserver' in window)) {
    els.forEach((el) => el.classList.add('in'));
    return () => {};
  }
  const io = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
  els.forEach((el) => io.observe(el));
  return () => io.disconnect();
}
