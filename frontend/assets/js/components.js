/**
 * Safe DOM component builders for NEXORA AI (uses textContent, never raw API innerHTML).
 */

export const PLACEHOLDER_IMAGE_URL = '/assets/images/placeholder.svg';

const SAFE_PRODUCT_IMAGE_RE = /^\/product-images\/[A-Za-z0-9._-]+$/;

export function resolveSafeImageUrl(rawUrl) {
  if (typeof rawUrl !== 'string') return PLACEHOLDER_IMAGE_URL;
  const trimmed = rawUrl.trim();
  if (!trimmed) return PLACEHOLDER_IMAGE_URL;
  if (trimmed === PLACEHOLDER_IMAGE_URL) return PLACEHOLDER_IMAGE_URL;
  if (trimmed.includes('..') || trimmed.includes('\\') || trimmed.includes('\0')) {
    return PLACEHOLDER_IMAGE_URL;
  }
  const lowered = trimmed.toLowerCase();
  if (
    lowered.startsWith('http://') ||
    lowered.startsWith('https://') ||
    lowered.startsWith('//') ||
    lowered.startsWith('data:') ||
    lowered.startsWith('javascript:') ||
    lowered.startsWith('file:') ||
    lowered.startsWith('vbscript:')
  ) {
    return PLACEHOLDER_IMAGE_URL;
  }
  if (SAFE_PRODUCT_IMAGE_RE.test(trimmed)) {
    return trimmed;
  }
  return PLACEHOLDER_IMAGE_URL;
}

export function renderProductThumbnail(
  item,
  { variant = 'thumb', showMatchBadge = false } = {}
) {
  const safeSrc = resolveSafeImageUrl(item?.image_url);
  const isPlaceholder =
    safeSrc === PLACEHOLDER_IMAGE_URL || Boolean(item?.image_is_placeholder);
  const fallbackAlt = item?.StockCode ? `Product ${item.StockCode}` : 'Product image';
  const altText =
    String(item?.image_alt || item?.Description || fallbackAlt).trim() || fallbackAlt;

  const isCard = variant === 'card';
  const img = el('img', {
    className: `nx-product-img${isPlaceholder ? ' is-placeholder' : ''}`,
    attrs: {
      src: safeSrc,
      alt: altText,
      loading: 'lazy',
      decoding: 'async',
      width: isCard ? '240' : '48',
      height: isCard ? '150' : '48',
    },
  });

  img.addEventListener('error', () => {
    if (
      img.dataset.fallbackApplied === '1' ||
      img.getAttribute('src') === PLACEHOLDER_IMAGE_URL
    ) {
      return;
    }
    img.dataset.fallbackApplied = '1';
    img.src = PLACEHOLDER_IMAGE_URL;
    img.classList.add('is-placeholder');
  });

  const wrapperAttrs = {};
  if (!isPlaceholder && item?.image_attribution) {
    const prefix =
      item?.image_match_type === 'category_fallback' ? 'Category visual · ' : '';
    wrapperAttrs.title = `${prefix}${String(item.image_attribution)}`;
  }

  const children = [img];
  if (
    showMatchBadge &&
    !isPlaceholder &&
    item?.image_match_type === 'category_fallback'
  ) {
    children.push(el('span', { className: 'nx-media-tag', text: 'Category' }));
  }

  return el('div', {
    className: `nx-product-media nx-product-media-${isCard ? 'card' : 'thumb'}`,
    attrs: wrapperAttrs,
    children,
  });
}

export function el(tag, { className = '', text = null, attrs = {}, children = [] } = {}) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== null && text !== undefined) node.textContent = String(text);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== null && v !== undefined) node.setAttribute(k, String(v));
  }
  for (const child of children) {
    if (child) node.appendChild(child);
  }
  return node;
}

export function renderBadge(label, tone = 'neutral') {
  return el('span', {
    className: `nx-badge nx-badge-${tone}`,
    children: [
      el('span', { className: 'nx-dot', attrs: { 'aria-hidden': 'true' } }),
      el('span', { text: label }),
    ],
  });
}

/**
 * Split a headline into animated BlurText word spans.
 * The accessible name stays on the parent (aria-label); spans are aria-hidden.
 */
export function splitBlurWords(text) {
  const words = String(text || '').split(/\s+/).filter(Boolean);
  const nodes = [];
  words.forEach((word, index) => {
    if (index > 0) {
      nodes.push(
        el('span', { className: 'nx-blur-word-space', attrs: { 'aria-hidden': 'true' } })
      );
    }
    nodes.push(
      el('span', {
        className: 'nx-blur-word',
        text: word,
        attrs: { 'aria-hidden': 'true' },
      })
    );
  });
  return nodes;
}

export function renderPageHeader({
  title,
  subtitle,
  badgeText = null,
  badgeTone = 'primary',
  actions = null,
}) {
  const rightItems = [];
  if (badgeText) rightItems.push(renderBadge(badgeText, badgeTone));
  if (actions) rightItems.push(actions);

  const titleNode = el('h1', {
    className: 'nx-page-title',
    attrs: { 'aria-label': String(title || '') },
    children: splitBlurWords(title),
  });

  const top = el('div', {
    className: 'nx-header-top',
    children: [
      titleNode,
      rightItems.length > 0
        ? el('div', { className: 'nx-header-actions', children: rightItems })
        : null,
    ],
  });
  return el('header', {
    className: 'nx-header-card',
    children: [
      top,
      subtitle ? el('p', { className: 'nx-page-subtitle', text: subtitle }) : null,
    ],
  });
}

export function renderSectionHead(title, caption = null) {
  return el('div', {
    className: 'nx-section-head',
    children: [
      el('h2', { className: 'nx-section-title', text: title }),
      caption ? el('p', { className: 'nx-section-caption', text: caption }) : null,
    ],
  });
}

function animateKpiValue(node, finalText) {
  if (
    typeof window === 'undefined' ||
    typeof window.requestAnimationFrame !== 'function' ||
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  ) {
    node.textContent = finalText;
    return;
  }

  const trimmed = String(finalText || '').trim();
  // Match pure integers (e.g. 4,338), decimals (0.0877), percentages (26.5%), or £ currency (£1,234.56)
  const match = trimmed.match(/^([£+-]?)([\d,]+(?:\.(\d+))?)(%?)$/);
  if (!match) {
    node.textContent = finalText;
    return;
  }

  const [, prefix, numBody, decimalsPart, suffix] = match;
  const target = Number(numBody.replace(/,/g, ''));
  if (!Number.isFinite(target) || target === 0) {
    node.textContent = finalText;
    return;
  }

  const decimals = decimalsPart ? decimalsPart.length : 0;
  const hasCommas = numBody.includes(',');
  const durationMs = 380;
  const start = performance.now();

  const fmt = new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
    useGrouping: hasCommas,
  });

  function step(now) {
    const t = Math.max(0, Math.min(1, (now - start) / durationMs));
    const eased = 1 - Math.pow(1 - t, 3);
    if (t >= 1) {
      node.textContent = finalText;
      return;
    }
    node.textContent = `${prefix}${fmt.format(target * eased)}${suffix}`;
    window.requestAnimationFrame(step);
  }

  window.requestAnimationFrame(step);
}

export function renderKpiCard({ label, value, helpText = null, accentColor = 'var(--nx-primary)' }) {
  const dot = el('span', { className: 'nx-kpi-accent', attrs: { 'aria-hidden': 'true' } });
  dot.style.backgroundColor = accentColor;

  const valueNode = el('div', { className: 'nx-kpi-value', text: value });
  animateKpiValue(valueNode, String(value ?? '—'));

  return el('article', {
    className: 'nx-kpi-card',
    children: [
      el('div', {
        className: 'nx-kpi-top',
        children: [el('span', { className: 'nx-kpi-label', text: label }), dot],
      }),
      valueNode,
      helpText ? el('div', { className: 'nx-kpi-help', text: helpText }) : null,
    ],
  });
}

export function renderStatStrip(items = []) {
  const cells = items.map((item) => {
    const valueText = String(item.value ?? '—');
    return el('div', {
      className: 'nx-stat-cell',
      children: [
        el('div', { className: 'nx-stat-label', text: item.label }),
        el('div', {
          className: 'nx-stat-value',
          text: valueText,
          attrs: { 'data-countup': '', 'data-countup-final': valueText },
        }),
        item.caption ? el('div', { className: 'nx-stat-caption', text: item.caption }) : null,
      ],
    });
  });
  return el('section', {
    className: 'nx-stat-strip',
    attrs: { 'aria-label': 'Key dataset metrics' },
    children: cells,
  });
}

export function renderInfoBanner(title, body, accentColor = 'var(--nx-primary)') {
  const banner = el('div', {
    className: 'nx-banner',
    children: [
      el('strong', { text: `${title}: ` }),
      document.createTextNode(String(body)),
    ],
  });
  banner.style.borderLeftColor = accentColor;
  return banner;
}

export function renderEmptyState(title, message) {
  return el('div', {
    className: 'nx-empty',
    children: [
      el('div', { className: 'nx-state-title', text: title }),
      el('p', { text: message }),
    ],
  });
}

export function renderErrorState(title, message, onRetry = null) {
  const children = [
    el('div', { className: 'nx-state-title', text: title }),
    el('p', { text: message }),
  ];

  if (typeof onRetry === 'function') {
    const btn = el('button', {
      className: 'nx-btn nx-btn-secondary',
      text: 'Retry Request',
      attrs: { type: 'button' },
    });
    btn.addEventListener('click', onRetry);
    children.push(el('div', { className: 'nx-state-actions', children: [btn] }));
  }

  return el('div', { className: 'nx-error', attrs: { role: 'alert' }, children });
}

export function renderLoadingSkeletons(count = 4, heightPx = 104) {
  const grid = el('div', { className: 'nx-kpi-grid' });
  for (let i = 0; i < count; i += 1) {
    const sk = el('div', { className: 'nx-skeleton', attrs: { 'aria-hidden': 'true' } });
    sk.style.height = `${heightPx}px`;
    grid.appendChild(sk);
  }
  return grid;
}

export function renderTable({ columns, rows }) {
  const theadRow = el('tr');
  for (const col of columns) {
    theadRow.appendChild(
      el('th', {
        className: col.numeric ? 'nx-num' : '',
        text: col.label,
      })
    );
  }

  const tbody = el('tbody');
  for (const row of rows) {
    const tr = el('tr');
    for (const col of columns) {
      const val = row[col.key];
      const classes = [];
      if (col.numeric) classes.push('nx-num');
      if (col.mono) classes.push('nx-mono');
      if (col.cellClass) classes.push(col.cellClass);
      if (typeof col.render === 'function') {
        const rendered = col.render(val, row);
        const td = el('td', { className: classes.join(' ') });
        if (rendered instanceof Node) {
          td.appendChild(rendered);
        } else if (rendered !== null && rendered !== undefined) {
          td.textContent = String(rendered);
        }
        tr.appendChild(td);
      } else {
        const formatted = typeof col.format === 'function' ? col.format(val, row) : (val ?? '—');
        tr.appendChild(el('td', { className: classes.join(' '), text: formatted }));
      }
    }
    tbody.appendChild(tr);
  }

  return el('div', {
    className: 'nx-table-wrap',
    children: [
      el('table', {
        className: 'nx-table',
        children: [el('thead', { children: [theadRow] }), tbody],
      }),
    ],
  });
}

export function renderComingSoonPlaceholder({ title, description, phaseLabel }) {
  const container = el('div');
  container.appendChild(
    renderPageHeader({
      title,
      subtitle: description,
      badgeText: phaseLabel,
      badgeTone: 'neutral',
    })
  );
  container.appendChild(
    el('div', {
      className: 'nx-placeholder',
      children: [
        el('div', { className: 'nx-state-title', text: 'Scheduled for Next Migration Phase' }),
        el('p', {
          text: 'The FastAPI backend endpoints for this module are implemented and verified. Interactive frontend controls will be wired in the upcoming phase.',
        }),
      ],
    })
  );
  return container;
}

export function showToast(message) {
  const host = document.getElementById('nx-toast-container');
  if (!host) return;
  const toast = el('div', { className: 'nx-toast', text: message });
  host.appendChild(toast);
  window.setTimeout(() => {
    toast.remove();
  }, 3200);
}
