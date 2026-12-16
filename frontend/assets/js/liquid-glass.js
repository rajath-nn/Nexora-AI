/**
 * Lightweight pointer-tracking optical Fresnel sheen for Liquid Glass cards.
 * Zero idle GPU/CPU usage: updates CSS custom properties only on pointermove.
 */

export function initLiquidGlassSheen() {
  if (
    typeof window === 'undefined' ||
    typeof document === 'undefined' ||
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ||
    window.matchMedia?.('(hover: none)').matches
  ) {
    return;
  }

  let rafId = 0;
  let pendingEvt = null;

  const SELECTOR = '.nx-kpi-card, .nx-product-card, .nx-benchmark-card';

  document.addEventListener(
    'pointermove',
    (evt) => {
      pendingEvt = evt;
      if (rafId) return;
      rafId = window.requestAnimationFrame(() => {
        rafId = 0;
        const e = pendingEvt;
        pendingEvt = null;
        if (!e || !e.target || typeof e.target.closest !== 'function') return;
        const card = e.target.closest(SELECTOR);
        if (!card) return;
        const rect = card.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        card.style.setProperty('--lg-mx', `${(e.clientX - rect.left).toFixed(1)}px`);
        card.style.setProperty('--lg-my', `${(e.clientY - rect.top).toFixed(1)}px`);
      });
    },
    { passive: true }
  );
}
