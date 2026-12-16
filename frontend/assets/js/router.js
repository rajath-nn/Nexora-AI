/**
 * Lightweight client-side hash router for NEXORA AI's six navigation destinations.
 */

import { cleanupCharts } from './charts.js';
import { destroyHero3D } from './hero3d.js';
import { cleanupMotion, refreshMotion, scrollToTop } from './premium-motion.js';
import { appState } from './state.js';
import { renderAbTestingView } from './views/ab-testing.js';
import { renderAssistantView } from './views/assistant.js';
import { renderDashboardView } from './views/dashboard.js';
import { renderEvaluationView } from './views/evaluation.js';
import { renderNextActionView } from './views/next-action.js';
import { renderRecommendationsView } from './views/recommendations.js';

export const ROUTES = Object.freeze({
  dashboard: {
    title: 'Dashboard',
    render: renderDashboardView,
  },
  recommendations: {
    title: 'Recommendations',
    render: renderRecommendationsView,
  },
  'next-action': {
    title: 'Next-Best-Action',
    render: renderNextActionView,
  },
  assistant: {
    title: 'AI Shopping Assistant',
    render: renderAssistantView,
  },
  'ab-testing': {
    title: 'A/B Testing',
    render: renderAbTestingView,
  },
  evaluation: {
    title: 'Model Evaluation',
    render: renderEvaluationView,
  },
});

function resolveRouteKey() {
  const raw = (window.location.hash || '#dashboard').replace(/^#/, '').trim();
  return Object.prototype.hasOwnProperty.call(ROUTES, raw) ? raw : 'dashboard';
}

export function navigateToCurrentRoute({ closeDrawer = null } = {}) {
  const key = resolveRouteKey();
  const route = ROUTES[key];
  appState.route = key;

  const main = document.getElementById('nx-main');
  const topbarTitle = document.getElementById('nx-topbar-title');
  if (topbarTitle) topbarTitle.textContent = route.title;
  document.title = `NEXORA AI | ${route.title}`;

  document.querySelectorAll('#nx-nav .nx-nav-link').forEach((link) => {
    const isActive = link.dataset.route === key;
    link.classList.toggle('is-active', isActive);
    if (isActive) {
      link.setAttribute('aria-current', 'page');
    } else {
      link.removeAttribute('aria-current');
    }
  });

  cleanupCharts();
  cleanupMotion();
  destroyHero3D();
  if (main) {
    main.replaceChildren();
    const viewNode = route.render();
    if (viewNode) main.appendChild(viewNode);
  }

  if (typeof window !== 'undefined' && typeof window.scrollTo === 'function') {
    scrollToTop();
  } else {
    window.scrollTo(0, 0);
  }
  if (main) {
    // Animate the freshly mounted view (hero, cards, blur title) this frame.
    window.requestAnimationFrame(() => refreshMotion(main));
  }
  if (typeof closeDrawer === 'function') {
    closeDrawer({ restoreFocus: false, focusMain: true });
  }
}
