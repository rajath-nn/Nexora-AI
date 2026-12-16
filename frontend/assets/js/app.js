/**
 * Application bootstrap for NEXORA AI web shell.
 */

import { apiClient } from './api.js';
import { updateChartsTheme } from './charts.js';
import { showToast } from './components.js';
import { navigateToCurrentRoute } from './router.js';
import { appState } from './state.js';
import { initThemeEngine } from './theme.js';
import { initLiquidGlassSheen } from './liquid-glass.js';
import { initPremiumMotion } from './premium-motion.js';

function updateHealthBadge(status, label) {
  appState.health.status = status;
  const pill = document.getElementById('nx-health-pill');
  const text = document.getElementById('nx-health-text');
  if (!pill || !text) return;

  pill.className = `nx-status-pill nx-status-${status}`;
  text.textContent = label;
}

export async function refreshBackendHealth({ notify = false } = {}) {
  updateHealthBadge('checking', 'Checking API…');
  try {
    const health = await apiClient.getHealth();
    appState.health.detail = health;
    if (health && health.status === 'ok' && health.db_ok) {
      updateHealthBadge('connected', 'API Connected');
      if (notify) showToast('Backend API and SQLite database connected.');
    } else {
      updateHealthBadge('degraded', 'API Degraded');
      if (notify) showToast('Backend API is reachable in degraded mode.');
    }
  } catch {
    appState.health.detail = null;
    updateHealthBadge('disconnected', 'API Disconnected');
    if (notify) showToast('Unable to reach backend /api/health endpoint.');
  }
}

function focusWithoutScroll(node) {
  if (!node || typeof node.focus !== 'function') return;
  try {
    node.focus({ preventScroll: true });
  } catch {
    node.focus();
  }
}

function getFocusableInSidebar(sidebar) {
  if (!sidebar || typeof sidebar.querySelectorAll !== 'function') return [];
  return Array.from(
    sidebar.querySelectorAll('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])')
  ).filter((node) => {
    if (typeof window !== 'undefined' && typeof window.getComputedStyle === 'function') {
      return window.getComputedStyle(node).display !== 'none';
    }
    return true;
  });
}

function initMobileDrawer() {
  const sidebar = document.getElementById('nx-sidebar');
  const menuBtn = document.getElementById('nx-menu-btn');
  const closeBtn = document.getElementById('nx-drawer-close');
  const backdrop = document.getElementById('nx-backdrop');
  const mobileMq =
    typeof window !== 'undefined' && typeof window.matchMedia === 'function'
      ? window.matchMedia('(max-width: 768px)')
      : null;

  const isMobileViewport = () => Boolean(mobileMq?.matches);

  const syncSidebarAccessibility = (isOpen) => {
    if (!sidebar) return;
    const hideFromTree = isMobileViewport() && !isOpen;
    if (hideFromTree) {
      sidebar.setAttribute('aria-hidden', 'true');
      sidebar.setAttribute('inert', '');
    } else {
      sidebar.removeAttribute('aria-hidden');
      sidebar.removeAttribute('inert');
    }
  };

  const closeDrawer = ({ restoreFocus = false, focusMain = false } = {}) => {
    if (!sidebar || !backdrop || !menuBtn) return;
    const wasOpen = sidebar.classList.contains('is-open');
    const activeInsideSidebar =
      typeof document !== 'undefined' &&
      document.activeElement &&
      typeof sidebar.contains === 'function' &&
      sidebar.contains(document.activeElement);

    if (wasOpen) {
      if (restoreFocus) {
        focusWithoutScroll(menuBtn);
      } else if (focusMain || activeInsideSidebar) {
        const main = document.getElementById('nx-main');
        if (main) {
          focusWithoutScroll(main);
        } else if (activeInsideSidebar && typeof document.activeElement?.blur === 'function') {
          document.activeElement.blur();
        }
      }
    }

    sidebar.classList.remove('is-open');
    backdrop.classList.remove('is-visible');
    document.body?.classList?.remove('nx-scroll-lock');
    menuBtn.setAttribute('aria-expanded', 'false');
    syncSidebarAccessibility(false);
  };

  const openDrawer = () => {
    if (!sidebar || !backdrop || !menuBtn) return;
    sidebar.classList.add('is-open');
    backdrop.classList.add('is-visible');
    if (isMobileViewport()) {
      document.body?.classList?.add('nx-scroll-lock');
    }
    menuBtn.setAttribute('aria-expanded', 'true');
    syncSidebarAccessibility(true);

    const focusables = getFocusableInSidebar(sidebar);
    const activeLink = sidebar.querySelector('.nx-nav-link.is-active') || focusables[0];
    activeLink?.focus?.();
  };

  const toggleDrawer = () => {
    if (!sidebar) return;
    if (sidebar.classList.contains('is-open')) {
      closeDrawer({ restoreFocus: true });
    } else {
      openDrawer();
    }
  };

  menuBtn?.addEventListener('click', toggleDrawer);
  closeBtn?.addEventListener('click', () => closeDrawer({ restoreFocus: true }));
  backdrop?.addEventListener('click', () => closeDrawer({ restoreFocus: true }));

  window.addEventListener('keydown', (evt) => {
    if (!sidebar?.classList.contains('is-open')) return;
    if (evt.key === 'Escape') {
      evt.preventDefault();
      closeDrawer({ restoreFocus: true });
      return;
    }
    if (evt.key === 'Tab' && isMobileViewport()) {
      const focusables = getFocusableInSidebar(sidebar);
      if (focusables.length === 0) return;
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (evt.shiftKey && document.activeElement === first) {
        evt.preventDefault();
        last.focus();
      } else if (!evt.shiftKey && document.activeElement === last) {
        evt.preventDefault();
        first.focus();
      }
    }
  });

  const handleViewportChange = () => {
    if (!isMobileViewport()) {
      closeDrawer({ restoreFocus: false });
    } else {
      syncSidebarAccessibility(Boolean(sidebar?.classList.contains('is-open')));
    }
  };

  if (mobileMq) {
    if (typeof mobileMq.addEventListener === 'function') {
      mobileMq.addEventListener('change', handleViewportChange);
    } else if (typeof mobileMq.addListener === 'function') {
      mobileMq.addListener(handleViewportChange);
    }
  }

  syncSidebarAccessibility(false);
  return closeDrawer;
}

function boot() {
  initThemeEngine({
    onThemeChange: () => {
      updateChartsTheme();
    },
  });

  const closeDrawer = initMobileDrawer();

  document.getElementById('nx-health-pill')?.addEventListener('click', () => {
    refreshBackendHealth({ notify: true });
  });

  window.addEventListener('hashchange', () => {
    navigateToCurrentRoute({ closeDrawer });
  });

  refreshBackendHealth();
  navigateToCurrentRoute({ closeDrawer });
  initLiquidGlassSheen();
  initPremiumMotion();
}

document.addEventListener('DOMContentLoaded', boot);
