/**
 * Persistent Light / Dark / System theme engine for NEXORA AI.
 */

import { appState } from './state.js';

export const THEME_STORAGE_KEY = 'nexora_theme';
export const VALID_THEME_PREFS = Object.freeze(['light', 'dark', 'system']);

function getBootHelpers() {
  const boot = typeof window !== 'undefined' ? window.__NEXORA_THEME_BOOT__ : null;
  if (boot && typeof boot.resolve === 'function' && typeof boot.readPref === 'function') {
    return boot;
  }
  const resolve = (pref) => {
    if (pref === 'light' || pref === 'dark') return pref;
    try {
      return typeof window !== 'undefined' &&
        typeof window.matchMedia === 'function' &&
        window.matchMedia('(prefers-color-scheme: dark)').matches
        ? 'dark'
        : 'light';
    } catch {
      return 'light';
    }
  };
  const readPref = () => {
    try {
      const saved =
        typeof window !== 'undefined' && window.localStorage
          ? window.localStorage.getItem(THEME_STORAGE_KEY)
          : null;
      return VALID_THEME_PREFS.includes(saved) ? saved : 'system';
    } catch {
      return 'system';
    }
  };
  return { key: THEME_STORAGE_KEY, resolve, readPref };
}

export function normalizeThemePreference(pref) {
  return VALID_THEME_PREFS.includes(pref) ? pref : 'system';
}

export function readThemePreference() {
  return getBootHelpers().readPref();
}

export function writeThemePreference(pref) {
  const normalized = normalizeThemePreference(pref);
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.setItem(THEME_STORAGE_KEY, normalized);
    }
  } catch {
    // Gracefully ignore unavailable or blocked localStorage
  }
  return normalized;
}

export function resolveTheme(pref) {
  return getBootHelpers().resolve(normalizeThemePreference(pref));
}

export function applyTheme(pref, { persist = true, onApply = null } = {}) {
  const normalized = persist ? writeThemePreference(pref) : normalizeThemePreference(pref);
  const resolved = resolveTheme(normalized);

  if (typeof document !== 'undefined' && document.documentElement) {
    document.documentElement.setAttribute('data-theme', resolved);
    document.documentElement.style.colorScheme = resolved;
  }

  appState.theme = {
    preference: normalized,
    resolved,
  };

  syncThemeSwitcherUI(normalized);

  if (typeof onApply === 'function') {
    onApply(resolved, normalized);
  }
  return { preference: normalized, resolved };
}

export function syncThemeSwitcherUI(activePref) {
  if (typeof document === 'undefined') return;
  const buttons = document.querySelectorAll('#nx-theme-switch .nx-theme-btn');
  buttons.forEach((btn) => {
    const isActive = btn.dataset.themePref === activePref;
    btn.classList.toggle('is-active', isActive);
    btn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
  });
}

export function initThemeEngine({ onThemeChange = null } = {}) {
  const initialPref = readThemePreference();
  applyTheme(initialPref, { persist: false, onApply: onThemeChange });

  if (typeof document !== 'undefined') {
    const container = document.getElementById('nx-theme-switch');
    container?.addEventListener('click', (evt) => {
      const btn = evt.target?.closest?.('.nx-theme-btn');
      if (!btn) return;
      const nextPref = btn.dataset.themePref;
      if (!VALID_THEME_PREFS.includes(nextPref)) return;
      applyTheme(nextPref, { persist: true, onApply: onThemeChange });
    });
  }

  if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
    const handleSystemChange = () => {
      if (appState.theme?.preference === 'system') {
        applyTheme('system', { persist: false, onApply: onThemeChange });
      }
    };
    if (typeof mediaQuery.addEventListener === 'function') {
      mediaQuery.addEventListener('change', handleSystemChange);
    } else if (typeof mediaQuery.addListener === 'function') {
      mediaQuery.addListener(handleSystemChange);
    }
  }
}
