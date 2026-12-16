/**
 * Executive Dashboard view powered by /api/dashboard/summary and /api/dashboard/analytics.
 */

import { apiClient } from '../api.js';
import { renderPlotlyChart } from '../charts.js';
import {
  el,
  renderBadge,
  renderEmptyState,
  renderErrorState,
  renderInfoBanner,
  renderLoadingSkeletons,
  renderPageHeader,
  renderProductThumbnail,
  renderSectionHead,
  renderStatStrip,
  renderTable,
  splitBlurWords,
} from '../components.js';
import { initHero3D } from '../hero3d.js';

const intFmt = new Intl.NumberFormat('en-US');

function formatMetric(val, digits = 4) {
  const num = Number(val);
  return Number.isFinite(num) ? num.toFixed(digits) : '—';
}

function makeChartCard({ title, subtitle, badgeText = null, className = '' }) {
  const headLeft = el('div', {
    children: [
      el('div', { className: 'nx-chart-title', text: title }),
      subtitle ? el('div', { className: 'nx-chart-subtitle', text: subtitle }) : null,
    ],
  });
  const head = el('div', {
    className: 'nx-chart-head',
    children: [headLeft, badgeText ? renderBadge(badgeText, 'neutral') : null],
  });
  const canvas = el('div', { className: 'nx-chart-canvas' });
  const cardClass = className ? `nx-chart-card ${className}` : 'nx-chart-card';
  const card = el('section', { className: cardClass, children: [head, canvas] });
  return { card, canvas };
}

function renderBenchmarkCard(summary) {
  const best = summary?.best_model;
  if (!best) return null;

  const kVal = best.k ?? 10;
  const evalCusts = intFmt.format(
    summary.evaluated_customers ?? best.evaluated_customers ?? 0
  );

  const lead = el('div', {
    className: 'nx-benchmark-lead',
    children: [
      el('div', { className: 'nx-benchmark-overline', text: 'Recommendation Benchmark' }),
      el('div', {
        className: 'nx-benchmark-title-row',
        children: [
          el('div', { className: 'nx-benchmark-model', text: String(best.model || '—') }),
          renderBadge(`Top NDCG@${kVal}`, 'primary'),
        ],
      }),
      el('p', {
        className: 'nx-benchmark-desc',
        text: `Chronological holdout evaluation across ${evalCusts} test customers with novel purchases.`,
      }),
    ],
  });

  const metricSpecs = [
    {
      label: `Precision@${kVal}`,
      value: formatMetric(best.precision_at_k),
      help: `Share of top-${kVal} items purchased in test window`,
    },
    {
      label: `Recall@${kVal}`,
      value: formatMetric(best.recall_at_k),
      help: `Share of novel test items retrieved in top-${kVal}`,
    },
    {
      label: `NDCG@${kVal}`,
      value: formatMetric(best.ndcg_at_k),
      help: 'Rank-aware gain on held-out test purchases',
    },
  ];

  const metricsGrid = el('div', {
    className: 'nx-benchmark-metrics',
    children: metricSpecs.map((m) =>
      el('div', {
        className: 'nx-benchmark-metric',
        children: [
          el('div', { className: 'nx-benchmark-metric-label', text: m.label }),
          el('div', {
            className: 'nx-benchmark-metric-value',
            text: m.value,
            attrs: { 'data-countup': '', 'data-countup-final': m.value },
          }),
          el('div', { className: 'nx-benchmark-metric-help', text: m.help }),
        ],
      })
    ),
  });

  return el('section', {
    className: 'nx-benchmark-card',
    attrs: { 'aria-label': 'Best recommendation model benchmark' },
    children: [lead, metricsGrid],
  });
}

function renderHero() {
  const canvas = el('canvas', {
    className: 'nx-hero-canvas',
    attrs: { 'data-hero3d': '', 'aria-hidden': 'true' },
  });
  const canvasWrap = el('div', {
    className: 'nx-hero-canvas-wrap',
    attrs: { 'aria-hidden': 'true' },
    children: [canvas],
  });

  // Shiny gradient must sit on each word span: background-clip:text on a
  // wrapper breaks when children are inline-block/transformed (BlurText).
  const shinyLine = splitBlurWords('Recommend. Optimize.').map((node) => {
    if (node.className.includes('nx-blur-word') && !node.className.includes('space')) {
      node.classList.add('nx-shiny-text');
    }
    return node;
  });

  const title = el('h2', {
    className: 'nx-hero-title',
    attrs: { 'aria-label': 'Predict. Personalize. Recommend. Optimize.' },
    children: [
      ...splitBlurWords('Predict. Personalize.'),
      el('br', { attrs: { 'aria-hidden': 'true' } }),
      ...shinyLine,
    ],
  });

  const chips = el('ul', {
    className: 'nx-hero-chips',
    children: [
      'Hybrid Recommender',
      'TruncatedSVD',
      'TF-IDF Retrieval',
      'Next-Best-Action',
      'A/B Testing',
    ].map((label) =>
      el('li', { className: 'nx-hero-chip', children: [el('span', { text: label })] })
    ),
  });

  const copy = el('div', {
    className: 'nx-hero-copy',
    children: [
      el('div', {
        className: 'nx-hero-badge',
        children: [renderBadge('Commerce Intelligence · UCI Online Retail', 'primary')],
      }),
      title,
      el('p', {
        className: 'nx-hero-sub',
        text: 'A next-best-action recommendation engine trained and benchmarked on 392,690 cleaned historical transactions — hybrid collaborative filtering, matrix factorization and TF-IDF retrieval with rigorous chronological offline evaluation.',
      }),
      el('div', {
        className: 'nx-hero-ctas',
        children: [
          el('a', {
            className: 'nx-btn nx-btn-primary nx-magnetic',
            text: 'Explore Recommendations',
            attrs: { href: '#recommendations' },
          }),
          el('a', {
            className: 'nx-btn nx-btn-secondary nx-magnetic',
            text: 'View Model Benchmarks',
            attrs: { href: '#evaluation' },
          }),
        ],
      }),
      chips,
    ],
  });

  return el('section', {
    className: 'nx-hero',
    attrs: { 'aria-label': 'NEXORA AI commerce intelligence overview' },
    children: [canvasWrap, copy],
  });
}

function renderMarquee() {
  const items = [
    'Hybrid Collaborative Filtering',
    'TruncatedSVD Matrix Factorization',
    'TF-IDF Content Retrieval',
    'Next-Best-Action Classifier',
    'Catalog-Grounded AI Assistant',
    'Sticky A/B Testing',
    'Precision · Recall · NDCG',
  ];
  // Fresh nodes per copy — appending the same Node twice would move, not clone.
  const buildSequence = () =>
    items.map((label) =>
      el('span', {
        className: 'nx-marquee-item',
        children: [
          el('span', { text: label }),
          el('span', { className: 'nx-marquee-sep', text: '◆', attrs: { 'aria-hidden': 'true' } }),
        ],
      })
    );
  return el('div', {
    className: 'nx-marquee',
    attrs: { 'aria-hidden': 'true' },
    children: [
      el('div', {
        className: 'nx-marquee-track',
        children: [...buildSequence(), ...buildSequence()],
      }),
    ],
  });
}

export function renderDashboardView() {
  const root = el('div');

  root.appendChild(
    renderPageHeader({
      title: 'Executive Overview',
      subtitle: 'Historical commerce performance and recommendation model evaluation.',
      badgeText: 'UCI Online Retail · Real Records',
      badgeTone: 'primary',
    })
  );

  const body = el('div');
  root.appendChild(body);

  async function loadDashboard() {
    body.replaceChildren(
      el('div', {
        className: 'nx-dash-skeleton',
        children: [
          renderLoadingSkeletons(1, 96),
          renderLoadingSkeletons(1, 132),
          renderLoadingSkeletons(2, 340),
        ],
      })
    );

    try {
      const [summary, analytics] = await Promise.all([
        apiClient.getDashboardSummary(),
        apiClient.getDashboardAnalytics(),
      ]);
      if (!body.isConnected) return;
      renderDashboardContent(body, summary, analytics);
    } catch (err) {
      if (!body.isConnected) return;
      const message =
        err && err.message
          ? err.message
          : 'Failed to load dashboard data from the backend API.';
      body.replaceChildren(
        renderErrorState('Unable to Load Dashboard Data', message, loadDashboard)
      );
    }
  }

  loadDashboard();
  return root;
}

function renderDashboardContent(container, summary, analytics) {
  const frag = document.createDocumentFragment();

  const dateMin = summary?.date_range?.train_date_min || '';
  const dateMax = summary?.date_range?.test_date_max || '';
  const dateLabel = dateMin && dateMax ? `${dateMin} to ${dateMax}` : 'Historical window';

  // 0. Three.js hero + technique marquee
  frag.appendChild(renderHero());
  frag.appendChild(renderMarquee());

  // 1. Compact Dataset Metric Strip
  frag.appendChild(
    renderStatStrip([
      {
        label: 'Unique Customers',
        value: intFmt.format(summary.customer_count ?? 0),
        caption: 'Distinct CustomerIDs in UCI dataset',
      },
      {
        label: 'Catalog Products',
        value: intFmt.format(summary.product_count ?? 0),
        caption: 'Active StockCodes in catalog',
      },
      {
        label: 'Clean Transactions',
        value: intFmt.format(summary.transaction_count ?? 0),
        caption: 'Valid non-cancelled line items',
      },
      {
        label: 'Completed Invoices',
        value: intFmt.format(summary.invoice_count ?? 0),
        caption: 'Unique purchase orders',
      },
    ])
  );

  // 2. Best Recommendation Model Benchmark Callout
  const benchmarkCard = renderBenchmarkCard(summary);
  if (benchmarkCard) {
    frag.appendChild(benchmarkCard);
  }

  // 3. Analytics Section (Row 1: Monthly Trend & Offline Model Comparison)
  frag.appendChild(
    renderSectionHead(
      'Commerce & Model Analytics',
      `Computed from cleaned UCI Online Retail records (${dateLabel}) and offline evaluation outputs.`
    )
  );

  const row1 = el('div', { className: 'nx-grid-2' });
  const monthlyCard = makeChartCard({
    title: 'Monthly Clean Transactions Over Time',
    subtitle: 'Line items per month across the cleaned UCI purchase history',
  });
  const evalCard = makeChartCard({
    title: 'Offline Recommendation Model Comparison',
    subtitle: 'Chronological holdout ranking metrics (Precision@10, Recall@10, NDCG@10)',
    badgeText: summary?.best_model?.model ? `Best: ${summary.best_model.model}` : null,
  });
  row1.append(monthlyCard.card, evalCard.card);
  frag.appendChild(row1);

  // 4. Analytics Section (Row 2: Top 10 Countries & Top 10 Products Table)
  const row2 = el('div', { className: 'nx-grid-2 nx-dash-row-balanced' });
  const countryCard = makeChartCard({
    title: 'Top 10 Countries by Unique Customers',
    subtitle: 'Customer distribution across primary markets',
  });

  const topProductsCard = el('section', {
    className: 'nx-chart-card nx-dash-products-card',
  });
  topProductsCard.appendChild(
    el('div', {
      className: 'nx-chart-head',
      children: [
        el('div', {
          children: [
            el('div', {
              className: 'nx-chart-title',
              text: 'Top 10 Products by Historical Quantity Sold',
            }),
            el('div', {
              className: 'nx-chart-subtitle',
              text: 'StockCode, catalog description, and cumulative units sold',
            }),
          ],
        }),
      ],
    })
  );

  const topProducts = Array.isArray(analytics.top_products) ? analytics.top_products : [];
  if (topProducts.length === 0) {
    topProductsCard.appendChild(
      renderEmptyState('No Product Data', 'No top product records were returned.')
    );
  } else {
    topProductsCard.appendChild(
      renderTable({
        columns: [
          {
            key: 'image_url',
            label: 'Image',
            cellClass: 'nx-thumb-cell',
            render: (_v, row) => renderProductThumbnail(row, { variant: 'thumb' }),
          },
          { key: 'StockCode', label: 'Stock Code', mono: true },
          { key: 'Description', label: 'Product Description' },
          {
            key: 'total_quantity_sold',
            label: 'Quantity Sold',
            numeric: true,
            format: (v) => intFmt.format(Number(v) || 0),
          },
        ],
        rows: topProducts,
      })
    );
  }

  row2.append(countryCard.card, topProductsCard);
  frag.appendChild(row2);

  // 5. Understated Dataset Context Disclosure
  const contextWrap = el('div', { className: 'nx-context-note' });
  contextWrap.appendChild(
    renderInfoBanner(
      'Dataset Context',
      `Analytics and recommendation benchmarks reflect historical purchase records from the UCI Online Retail dataset (${dateLabel}). The source dataset does not include browsing, dwell-time, or cart abandonment events.`
    )
  );
  frag.appendChild(contextWrap);

  // Mount DOM first so Plotly measures real container widths
  container.replaceChildren(frag);

  // Mount the Three.js hero scene now that the canvas has real dimensions
  const heroCanvas = container.querySelector('[data-hero3d]');
  if (heroCanvas) void initHero3D(heroCanvas);

  // Render Plotly Charts
  const monthly = Array.isArray(analytics.monthly_transactions)
    ? analytics.monthly_transactions
    : [];
  renderPlotlyChart(
    monthlyCard.canvas,
    monthly.length
      ? (theme) => [
          {
            x: monthly.map((d) => d.month),
            y: monthly.map((d) => d.transactions),
            type: 'scatter',
            mode: 'lines+markers',
            name: 'Transactions',
            line: { color: theme.palette[0], width: 2.5 },
            marker: { size: 5, color: theme.palette[0] },
            fill: 'tozeroy',
            fillcolor: theme.areaFill,
            hovertemplate: '%{x|%b %Y}<br>Line items: %{y:,}<extra></extra>',
          },
        ]
      : [],
    (_theme, width) => ({
      showlegend: false,
      height: width && width < 480 ? 300 : 360,
      margin: { l: width && width < 480 ? 44 : 52, r: 16, t: 24, b: 44 },
      xaxis: { title: 'Month', automargin: true },
      yaxis: { title: 'Transaction Line Items', automargin: true },
    })
  );

  const models = Array.isArray(analytics.model_comparison) ? analytics.model_comparison : [];
  renderPlotlyChart(
    evalCard.canvas,
    models.length
      ? (theme) => [
          {
            name: 'Precision@10',
            x: models.map((m) => m.model),
            y: models.map((m) => m.precision_at_k),
            type: 'bar',
            marker: { color: theme.palette[0] },
          },
          {
            name: 'Recall@10',
            x: models.map((m) => m.model),
            y: models.map((m) => m.recall_at_k),
            type: 'bar',
            marker: { color: theme.palette[1] },
          },
          {
            name: 'NDCG@10',
            x: models.map((m) => m.model),
            y: models.map((m) => m.ndcg_at_k),
            type: 'bar',
            marker: { color: theme.palette[2] },
          },
        ]
      : [],
    (_theme, width) => ({
      barmode: 'group',
      bargap: 0.24,
      height: width && width < 480 ? 310 : 360,
      margin: { l: width && width < 480 ? 42 : 48, r: 16, t: 32, b: 44 },
      xaxis: { title: 'Model', automargin: true },
      yaxis: { title: 'Score', automargin: true },
    })
  );

  const countries = Array.isArray(analytics.top_countries)
    ? [...analytics.top_countries].reverse()
    : [];
  renderPlotlyChart(
    countryCard.canvas,
    countries.length
      ? (theme) => [
          {
            x: countries.map((c) => c.customers),
            y: countries.map((c) => c.country),
            type: 'bar',
            orientation: 'h',
            name: 'Customers',
            marker: { color: theme.palette[1] },
            hovertemplate: '%{y}<br>Customers: %{x:,}<extra></extra>',
          },
        ]
      : [],
    (_theme, width) => {
      const isCompact = Boolean(width && width < 480);
      return {
        showlegend: false,
        bargap: 0.28,
        height: isCompact ? 340 : 480,
        margin: { l: isCompact ? 96 : 132, r: isCompact ? 14 : 22, t: 20, b: 44 },
        xaxis: { title: 'Unique Customers', automargin: true },
        yaxis: { title: '', automargin: true },
      };
    }
  );
}
