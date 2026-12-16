/**
 * NEXORA AI — Premium motion engine.
 *
 * React-Bits-style effects (blur text, spotlight, tilt, magnetic, marquee
 * hover-pause, shiny text) + GSAP ScrollTrigger reveals + Lenis smooth
 * scrolling, ported to this vanilla-JS app. Libraries load lazily from CDN;
 * if they are unreachable (offline demo), an IntersectionObserver fallback
 * provides the same reveals so content is never stuck hidden.
 *
 * Lifecycle: initPremiumMotion() once at boot (app.js), refreshMotion(main)
 * after every route render / async content swap (router.js + MutationObserver),
 * cleanupMotion() before route teardown (router.js).
 */

const GSAP_URL = 'https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js';
const SCROLLTRIGGER_URL =
  'https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/ScrollTrigger.min.js';
const LENIS_URL = 'https://cdn.jsdelivr.net/npm/lenis@1.1.14/dist/lenis.min.js';
const CDN_TIMEOUT_MS = 6000;

const REVEAL_SELECTOR = [
  '.nx-hero',
  '.nx-chart-card',
  '.nx-benchmark-card',
  '.nx-stat-strip',
  '.nx-kpi-grid',
  '.nx-card',
  '.nx-banner',
  '.nx-section-head',
  '.nx-product-card',
  '.nx-rec-toolbar-card',
  '.nx-details',
  '.nx-empty',
  '.nx-error',
  '[data-reveal]',
].join(',');

const SPOTLIGHT_SELECTOR =
  '.nx-chart-card, .nx-card, .nx-product-card, .nx-benchmark-card, .nx-hero, .nx-kpi-card';
const TILT_SELECTOR = '.nx-product-card, .nx-kpi-card';
const MAGNETIC_SELECTOR = '.nx-btn-primary, .nx-magnetic';
const BLUR_WORD_SELECTOR = '.nx-page-title .nx-blur-word, .nx-hero-title .nx-blur-word';

const state = {
  initialized: false,
  reducedMotion: false,
  finePointer: false,
  gsap: null,
  ScrollTrigger: null,
  lenis: null,
  triggers: [],
  revealObserver: null,
  counterObserver: null,
  mutationObserver: null,
  refreshTimer: 0,
  pointerFrame: 0,
  pendingPointerEvent: null,
  tiltEl: null,
  magneticEl: null,
  bodyClassObserver: null,
};

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = src;
    script.async = true;
    const timer = window.setTimeout(() => reject(new Error(`Timeout: ${src}`)), CDN_TIMEOUT_MS);
    script.onload = () => {
      window.clearTimeout(timer);
      resolve();
    };
    script.onerror = () => {
      window.clearTimeout(timer);
      reject(new Error(`Failed: ${src}`));
    };
    document.head.appendChild(script);
  });
}

async function loadMotionLibraries() {
  try {
    await loadScript(GSAP_URL);
    await loadScript(SCROLLTRIGGER_URL);
    if (window.gsap && window.ScrollTrigger) {
      state.gsap = window.gsap;
      state.ScrollTrigger = window.ScrollTrigger;
      state.gsap.registerPlugin(state.ScrollTrigger);
      // Avoid refresh storms from mobile address-bar resizes during scroll.
      state.ScrollTrigger.config({ ignoreMobileResize: true });
    }
  } catch {
    state.gsap = null;
    state.ScrollTrigger = null;
  }
  try {
    await loadScript(LENIS_URL);
  } catch {
    // Lenis is progressive enhancement only — native scrolling remains.
  }
}

function initLenis() {
  if (state.reducedMotion || !window.Lenis || state.lenis) return;
  try {
    state.lenis = new window.Lenis({ duration: 1.05, smoothWheel: true });
  } catch {
    state.lenis = null;
    return;
  }
  document.documentElement.classList.add('lenis', 'lenis-smooth');
  if (state.gsap) {
    state.lenis.on('scroll', () => state.ScrollTrigger?.update());
    state.gsap.ticker.add((time) => state.lenis.raf(time * 1000));
    state.gsap.ticker.lagSmoothing(0);
  } else {
    const rafLoop = (time) => {
      state.lenis?.raf(time);
      if (state.lenis) window.requestAnimationFrame(rafLoop);
    };
    window.requestAnimationFrame(rafLoop);
  }
}

export function scrollToTop() {
  if (state.lenis) {
    state.lenis.scrollTo(0, { immediate: true, force: true });
  }
  if (typeof window !== 'undefined') window.scrollTo(0, 0);
}

/* ------------------------------------------------------------------ */
/* Count-up numbers                                                    */
/* ------------------------------------------------------------------ */

function parseCountTarget(finalText) {
  const trimmed = String(finalText || '').trim();
  const match = trimmed.match(/^([£$+-]?)([\d,]+(?:\.(\d+))?)(%?)$/);
  if (!match) return null;
  const [, prefix, numBody, decimalsPart, suffix] = match;
  const target = Number(numBody.replace(/,/g, ''));
  if (!Number.isFinite(target)) return null;
  return {
    prefix,
    suffix,
    target,
    decimals: decimalsPart ? decimalsPart.length : 0,
    grouping: numBody.includes(','),
  };
}

function animateCountUp(node) {
  const finalText = node.dataset.countupFinal || node.textContent || '';
  const parsed = parseCountTarget(finalText);
  if (!parsed || parsed.target === 0 || state.reducedMotion) {
    node.textContent = finalText;
    return;
  }
  const fmt = new Intl.NumberFormat('en-US', {
    minimumFractionDigits: parsed.decimals,
    maximumFractionDigits: parsed.decimals,
    useGrouping: parsed.grouping,
  });
  const durationMs = 1100;
  const start = performance.now();
  const step = (now) => {
    if (!node.isConnected) return;
    const t = Math.min(1, Math.max(0, (now - start) / durationMs));
    const eased = 1 - Math.pow(1 - t, 4);
    node.textContent = `${parsed.prefix}${fmt.format(parsed.target * eased)}${parsed.suffix}`;
    if (t < 1) window.requestAnimationFrame(step);
    else node.textContent = finalText;
  };
  window.requestAnimationFrame(step);
}

function initCountUps(root) {
  const nodes = root.querySelectorAll('[data-countup]:not([data-countup-init])');
  nodes.forEach((node) => {
    node.dataset.countupInit = '1';
    if (state.reducedMotion) return;
    if (!state.counterObserver) {
      state.counterObserver = new IntersectionObserver(
        (entries) => {
          for (const entry of entries) {
            if (entry.isIntersecting) {
              animateCountUp(entry.target);
              state.counterObserver.unobserve(entry.target);
            }
          }
        },
        { threshold: 0.4 }
      );
    }
    state.counterObserver.observe(node);
  });
}

/* ------------------------------------------------------------------ */
/* Meter fills                                                         */
/* ------------------------------------------------------------------ */

function initMeterFills(root) {
  root.querySelectorAll('.nx-meter-fill:not([data-meter-init])').forEach((fill) => {
    fill.dataset.meterInit = '1';
    const target = fill.style.width;
    if (!target || state.reducedMotion) return;
    fill.style.width = '0%';
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          window.requestAnimationFrame(() =>
            window.requestAnimationFrame(() => {
              if (fill.isConnected) fill.style.width = target;
            })
          );
          observer.disconnect();
        }
      },
      { threshold: 0.3 }
    );
    observer.observe(fill);
  });
}

/* ------------------------------------------------------------------ */
/* BlurText words                                                      */
/* ------------------------------------------------------------------ */

function initBlurWords(root) {
  // NOTE: do not append :not(...) to the comma-list selector — it would only
  // filter the last branch. Filter already-initialized nodes here instead.
  const words = Array.from(root.querySelectorAll(BLUR_WORD_SELECTOR)).filter(
    (word) => !word.dataset.motionInit
  );
  if (words.length === 0 || state.reducedMotion) return;
  words.forEach((word) => {
    word.dataset.motionInit = '1';
  });
  const animation = Array.from(words).map((word, index) =>
    word.animate(
      [
        { opacity: 0, transform: 'translateY(14px)', filter: 'blur(8px)' },
        { opacity: 1, transform: 'translateY(0)', filter: 'blur(0px)' },
      ],
      {
        duration: 650,
        delay: Math.min(index * 55, 420),
        easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
        fill: 'backwards',
      }
    )
  );
  void Promise.allSettled(animation.map((a) => a.finished));
}

/* ------------------------------------------------------------------ */
/* Scroll reveals                                                      */
/* ------------------------------------------------------------------ */

function outermostCandidates(root) {
  // Filter in JS: appending :not(...) to REVEAL_SELECTOR's comma list would
  // only apply to the last branch and re-hide already-revealed cards.
  const all = Array.from(root.querySelectorAll(REVEAL_SELECTOR)).filter(
    (candidate) => !candidate.dataset.motionInit
  );
  return all.filter((candidate) => {
    let ancestor = candidate.parentElement;
    while (ancestor && ancestor !== root.parentElement) {
      if (ancestor.matches?.(REVEAL_SELECTOR)) return false;
      ancestor = ancestor.parentElement;
    }
    return true;
  });
}

function initReveals(root) {
  const candidates = outermostCandidates(root);
  if (candidates.length === 0) return 0;

  if (state.reducedMotion) {
    candidates.forEach((el) => {
      el.dataset.motionInit = '1';
    });
    return 0;
  }

  candidates.forEach((el, index) => {
    el.dataset.motionInit = '1';
    el.dataset.lenisPrevent = el.dataset.lenisPrevent || '';
    // Respect elements already carrying their own CSS entrance (KPI cards).
    const delay = Math.min((index % 4) * 0.07, 0.21);

    if (state.gsap && state.ScrollTrigger) {
      // Transform + opacity only (compositor fast path). Animating filter
      // blur on large cards repaints Plotly SVGs every frame → scroll jank.
      state.gsap.set(el, { opacity: 0, y: 28 });
      const trigger = state.ScrollTrigger.create({
        trigger: el,
        start: 'top 92%',
        once: true,
        onEnter: () =>
          state.gsap.to(el, {
            opacity: 1,
            y: 0,
            duration: 0.85,
            delay,
            ease: 'power3.out',
            overwrite: true,
            clearProps: 'transform',
            onComplete: () => state.gsap.set(el, { clearProps: 'opacity' }),
          }),
      });
      state.triggers.push(trigger);
    } else {
      el.setAttribute('data-motion-reveal', '');
      if (!state.revealObserver) {
        state.revealObserver = new IntersectionObserver(
          (entries) => {
            for (const entry of entries) {
              if (entry.isIntersecting) {
                entry.target.classList.add('is-revealed');
                state.revealObserver.unobserve(entry.target);
              }
            }
          },
          { threshold: 0.12, rootMargin: '0px 0px -6% 0px' }
        );
      }
      state.revealObserver.observe(el);
    }
  });
  return candidates.length;
}

/* ------------------------------------------------------------------ */
/* Spotlight / tilt / magnetic (delegated pointer handling)            */
/* ------------------------------------------------------------------ */

function releaseTilt(el) {
  if (!el) return;
  el.style.transition = 'transform 480ms cubic-bezier(0.22, 1, 0.36, 1)';
  el.style.transform = '';
  window.setTimeout(() => {
    el.style.transition = '';
  }, 500);
  if (state.tiltEl === el) state.tiltEl = null;
}

function releaseMagnetic(el) {
  if (!el) return;
  el.style.transition = 'transform 420ms cubic-bezier(0.34, 1.56, 0.64, 1)';
  el.style.transform = '';
  window.setTimeout(() => {
    el.style.transition = '';
  }, 440);
  if (state.magneticEl === el) state.magneticEl = null;
}

function handlePointerMove(evt) {
  const target = evt.target;
  if (!target || typeof target.closest !== 'function') return;

  // Spotlight position (works for mouse-fine pointers)
  const spot = target.closest(SPOTLIGHT_SELECTOR);
  if (spot) {
    const rect = spot.getBoundingClientRect();
    if (rect.width && rect.height) {
      const mx = `${((evt.clientX - rect.left) / rect.width) * 100}%`;
      const my = `${((evt.clientY - rect.top) / rect.height) * 100}%`;
      spot.style.setProperty('--nx-mx', mx);
      spot.style.setProperty('--nx-my', my);
      spot.style.setProperty('--lg-mx', `${(evt.clientX - rect.left).toFixed(1)}px`);
      spot.style.setProperty('--lg-my', `${(evt.clientY - rect.top).toFixed(1)}px`);
    }
  }

  if (!state.finePointer || state.reducedMotion) return;

  // Tilt
  const tilt = target.closest(TILT_SELECTOR);
  if (tilt !== state.tiltEl) {
    releaseTilt(state.tiltEl);
    if (tilt) {
      tilt.classList.add('nx-tilt');
      state.tiltEl = tilt;
    }
  }
  if (tilt) {
    const rect = tilt.getBoundingClientRect();
    if (rect.width && rect.height) {
      const px = (evt.clientX - rect.left) / rect.width - 0.5;
      const py = (evt.clientY - rect.top) / rect.height - 0.5;
      const max = tilt.classList.contains('nx-product-card') ? 4 : 2.5;
      tilt.style.transition = 'transform 120ms ease-out';
      tilt.style.transform =
        `perspective(900px) rotateX(${(-py * max).toFixed(2)}deg) ` +
        `rotateY(${(px * max).toFixed(2)}deg) translateY(-2px)`;
    }
  }

  // Magnetic buttons
  const magnetic = target.closest(MAGNETIC_SELECTOR);
  if (magnetic !== state.magneticEl) {
    releaseMagnetic(state.magneticEl);
    if (magnetic) state.magneticEl = magnetic;
  }
  if (magnetic) {
    const rect = magnetic.getBoundingClientRect();
    if (rect.width && rect.height) {
      const px = evt.clientX - (rect.left + rect.width / 2);
      const py = evt.clientY - (rect.top + rect.height / 2);
      magnetic.style.transition = 'transform 120ms ease-out';
      magnetic.style.transform = `translate(${(px * 0.18).toFixed(1)}px, ${(py * 0.28).toFixed(1)}px)`;
    }
  }
}

function initPointerEffects() {
  document.addEventListener(
    'pointermove',
    (evt) => {
      state.pendingPointerEvent = evt;
      if (state.pointerFrame) return;
      state.pointerFrame = window.requestAnimationFrame(() => {
        state.pointerFrame = 0;
        const pending = state.pendingPointerEvent;
        state.pendingPointerEvent = null;
        if (pending) handlePointerMove(pending);
      });
    },
    { passive: true }
  );
  document.addEventListener(
    'pointerleave',
    () => {
      releaseTilt(state.tiltEl);
      releaseMagnetic(state.magneticEl);
    },
    { passive: true }
  );
}

/* ------------------------------------------------------------------ */
/* Scroll progress + orb parallax                                      */
/* ------------------------------------------------------------------ */

function initScrollChrome() {
  const progress = document.getElementById('nx-scroll-progress');
  let ticking = false;
  let idleTimer = 0;

  const update = () => {
    ticking = false;
    const doc = document.documentElement;
    const max = Math.max(1, doc.scrollHeight - window.innerHeight);
    const ratio = Math.min(1, Math.max(0, (window.scrollY || 0) / max));
    if (progress) progress.style.transform = `scaleX(${ratio.toFixed(4)})`;
    // NOTE: no full-screen orb-layer parallax on scroll — translating a
    // viewport-sized gradient layer repaints it every frame (visible jank).
    // The orbs keep their own CSS drift animation instead.
  };
  const onScroll = () => {
    // Toggle the paint kill-switch (see premium-motion.css): backdrop-blur
    // is dropped while actively scrolling and restored after 140ms idle.
    document.documentElement.classList.add('nx-is-scrolling');
    window.clearTimeout(idleTimer);
    idleTimer = window.setTimeout(
      () => document.documentElement.classList.remove('nx-is-scrolling'),
      140
    );
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(update);
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  update();
}

/* ------------------------------------------------------------------ */
/* Public API                                                          */
/* ------------------------------------------------------------------ */

export function refreshMotion(root = null) {
  const scope =
    root ||
    (typeof document !== 'undefined' ? document.getElementById('nx-main') : null) ||
    document.body;
  if (!scope) return;

  // Nested-scroll regions must opt out of Lenis smoothing.
  scope.querySelectorAll('.nx-chat-stream, .nx-table-wrap').forEach((node) => {
    node.setAttribute('data-lenis-prevent', '');
  });
  scope.querySelectorAll(SPOTLIGHT_SELECTOR).forEach((node) => {
    node.classList.add('nx-spotlight');
  });

  initBlurWords(scope);
  initCountUps(scope);
  initMeterFills(scope);
  const addedReveals = initReveals(scope);

  // ScrollTrigger.refresh() re-measures every trigger — only pay for it when
  // new reveal elements actually appeared (or on first load, handled by the
  // window-load listener), never on unrelated DOM churn (Plotly hover, etc.).
  if (addedReveals > 0 && state.ScrollTrigger) {
    window.setTimeout(() => state.ScrollTrigger?.refresh(), 320);
  }
}

export function cleanupMotion() {
  for (const trigger of state.triggers) {
    try {
      trigger.kill();
    } catch {
      // Detached node — ignore
    }
  }
  state.triggers = [];
  if (state.revealObserver) {
    state.revealObserver.disconnect();
    state.revealObserver = null;
  }
  if (state.counterObserver) {
    state.counterObserver.disconnect();
    state.counterObserver = null;
  }
  if (state.gsap) {
    const main = document.getElementById('nx-main');
    const scoped = main?.querySelectorAll('[data-motion-init]');
    if (scoped?.length) {
      state.gsap.set(Array.from(scoped), { clearProps: 'all' });
    }
  }
  releaseTilt(state.tiltEl);
  releaseMagnetic(state.magneticEl);
}

async function initLibrariesAndRefresh() {
  await loadMotionLibraries();
  initLenis();
  if (!state.gsap || !state.ScrollTrigger) {
    document.documentElement.classList.add('nx-io-motion');
  }
  refreshMotion();
  if (state.ScrollTrigger) {
    window.addEventListener('load', () => state.ScrollTrigger?.refresh(), { once: true });
  }
}

export function initPremiumMotion() {
  if (state.initialized || typeof window === 'undefined' || typeof document === 'undefined') {
    return;
  }
  state.initialized = true;
  state.reducedMotion = Boolean(
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  );
  state.finePointer = Boolean(
    window.matchMedia?.('(hover: hover) and (pointer: fine)').matches
  );

  initScrollChrome();
  initPointerEffects();
  refreshMotion();

  // Pause Lenis while the mobile drawer scroll-locks the body.
  state.bodyClassObserver = new MutationObserver(() => {
    const locked = document.body.classList.contains('nx-scroll-lock');
    if (locked) state.lenis?.stop();
    else state.lenis?.start();
  });
  state.bodyClassObserver.observe(document.body, {
    attributes: true,
    attributeFilter: ['class'],
  });

  // Re-scan after async view content swaps (dashboard fetch, results, …).
  // Plotly churns DOM constantly (hover tooltips, resizes) — only refresh
  // when an added node actually contains something motion cares about.
  const main = document.getElementById('nx-main');
  if (main) {
    const RELEVANT_SELECTOR = `${REVEAL_SELECTOR}, [data-countup], .nx-blur-word, canvas`;
    state.mutationObserver = new MutationObserver((records) => {
      const relevant = records.some((record) =>
        Array.from(record.addedNodes).some(
          (node) =>
            node.nodeType === 1 &&
            (node.matches?.(RELEVANT_SELECTOR) || node.querySelector?.(RELEVANT_SELECTOR))
        )
      );
      if (!relevant) return;
      window.clearTimeout(state.refreshTimer);
      state.refreshTimer = window.setTimeout(() => refreshMotion(main), 160);
    });
    state.mutationObserver.observe(main, { childList: true, subtree: true });
  }

  void initLibrariesAndRefresh();
}
