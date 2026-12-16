/**
 * Theme-aware Plotly.js chart helpers driven by CSS semantic tokens.
 */

import { renderEmptyState } from './components.js';

export const CHART_COLORS = ['#635bdb', '#0284c7', '#16a085', '#d97706', '#6b7280'];

const activeChartEntries = new Map();

function readCssVar(styles, name, fallback) {
  if (!styles) return fallback;
  const val = styles.getPropertyValue(name)?.trim();
  return val || fallback;
}

export function getChartThemeTokens() {
  const isDark =
    typeof document !== 'undefined' &&
    document.documentElement?.getAttribute('data-theme') === 'dark';

  const styles =
    typeof window !== 'undefined' &&
    typeof window.getComputedStyle === 'function' &&
    typeof document !== 'undefined' &&
    document.documentElement
      ? window.getComputedStyle(document.documentElement)
      : null;

  const palette = [
    readCssVar(styles, '--nx-primary', isDark ? '#7a73ff' : '#635bdb'),
    readCssVar(styles, '--nx-info', isDark ? '#38bdf8' : '#0284c7'),
    readCssVar(styles, '--nx-success', isDark ? '#2dd4bf' : '#16a085'),
    readCssVar(styles, '--nx-warning', isDark ? '#f59e0b' : '#d97706'),
    readCssVar(styles, '--nx-muted', isDark ? '#8b93a3' : '#6b7280'),
  ];

  return {
    isDark,
    palette,
    text: readCssVar(styles, '--nx-chart-text', isDark ? '#f3f4f6' : '#171a22'),
    muted: readCssVar(styles, '--nx-chart-muted', isDark ? '#8b93a3' : '#6b7280'),
    grid: readCssVar(styles, '--nx-chart-grid', isDark ? '#222634' : '#eeeeea'),
    line: readCssVar(styles, '--nx-chart-line', isDark ? '#2a2f3d' : '#e5e5df'),
    hoverBg: readCssVar(styles, '--nx-chart-hover-bg', isDark ? '#1e222d' : '#ffffff'),
    hoverBorder: readCssVar(styles, '--nx-chart-hover-border', isDark ? '#3b4254' : '#d0d0c8'),
    areaFill: readCssVar(
      styles,
      '--nx-chart-fill',
      isDark ? 'rgba(122, 115, 255, 0.14)' : 'rgba(99, 91, 219, 0.1)'
    ),
    heatmapLow: readCssVar(styles, '--nx-chart-heatmap-low', isDark ? '#1e222d' : '#f1f1ec'),
    heatmapMid: readCssVar(styles, '--nx-chart-heatmap-mid', isDark ? '#5b54c7' : '#a5a0f0'),
    heatmapHigh: readCssVar(styles, '--nx-chart-heatmap-high', isDark ? '#7a73ff' : '#5249c9'),
    heatmapTextLow: readCssVar(
      styles,
      '--nx-chart-heatmap-text-low',
      isDark ? '#f3f4f6' : '#171a22'
    ),
    heatmapTextHigh: readCssVar(styles, '--nx-chart-heatmap-text-high', '#ffffff'),
  };
}

export function buildBaseLayout(overrides = {}, theme = getChartThemeTokens()) {
  const baseXAxis = {
    gridcolor: theme.grid,
    linecolor: theme.line,
    zerolinecolor: theme.line,
    automargin: true,
    tickfont: { color: theme.muted, size: 11 },
    titlefont: { color: theme.muted, size: 11 },
  };
  const baseYAxis = {
    gridcolor: theme.grid,
    linecolor: theme.line,
    zerolinecolor: theme.line,
    automargin: true,
    tickfont: { color: theme.muted, size: 11 },
    titlefont: { color: theme.muted, size: 11 },
  };
  const { xaxis: xOverride, yaxis: yOverride, ...restOverrides } = overrides || {};

  return {
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    font: {
      family: 'Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif',
      size: 12,
      color: theme.text,
    },
    colorway: theme.palette,
    height: 340,
    margin: { l: 48, r: 18, t: 28, b: 44 },
    hoverlabel: {
      bgcolor: theme.hoverBg,
      bordercolor: theme.hoverBorder,
      font: { color: theme.text, size: 12 },
    },
    legend: {
      orientation: 'h',
      yanchor: 'bottom',
      y: 1.02,
      xanchor: 'right',
      x: 1,
      font: { color: theme.muted, size: 11 },
    },
    ...restOverrides,
    xaxis: xOverride ? { ...baseXAxis, ...xOverride } : baseXAxis,
    yaxis: yOverride ? { ...baseYAxis, ...yOverride } : baseYAxis,
  };
}

function resolvePlotArgs(tracesOrBuilder, layoutOrBuilder, theme, width = 0) {
  const traces =
    typeof tracesOrBuilder === 'function' ? tracesOrBuilder(theme, width) : tracesOrBuilder;
  const layoutOverrides =
    typeof layoutOrBuilder === 'function' ? layoutOrBuilder(theme, width) : layoutOrBuilder;
  return { traces, layout: buildBaseLayout(layoutOverrides, theme) };
}

function attachChartResizeObserver(container) {
  if (typeof ResizeObserver === 'undefined') return null;
  let lastWidth = container.clientWidth || 0;
  let frameId = 0;

  const observer = new ResizeObserver((entries) => {
    const entry = entries[0];
    if (!entry) return;
    const nextWidth = Math.round(entry.contentRect.width);
    if (!nextWidth || Math.abs(nextWidth - lastWidth) < 4) return;
    lastWidth = nextWidth;

    if (frameId) window.cancelAnimationFrame(frameId);
    frameId = window.requestAnimationFrame(() => {
      if (!container.isConnected || typeof window.Plotly === 'undefined') return;
      const chartState = activeChartEntries.get(container);
      if (chartState && typeof chartState.layoutOrBuilder === 'function') {
        const theme = getChartThemeTokens();
        const { traces, layout } = resolvePlotArgs(
          chartState.tracesOrBuilder,
          chartState.layoutOrBuilder,
          theme,
          nextWidth
        );
        if (typeof window.Plotly.react === 'function') {
          window.Plotly.react(container, traces, layout, chartState.config);
          return;
        }
      }
      if (window.Plotly.Plots && typeof window.Plotly.Plots.resize === 'function') {
        window.Plotly.Plots.resize(container);
      }
    });
  });

  observer.observe(container);
  return {
    disconnect() {
      if (frameId) window.cancelAnimationFrame(frameId);
      observer.disconnect();
    },
  };
}

export function renderPlotlyChart(container, tracesOrBuilder, layoutOrBuilder = {}) {
  if (!container) return false;

  const prevEntry = activeChartEntries.get(container);
  if (prevEntry?.resizeHandle) {
    prevEntry.resizeHandle.disconnect();
  }

  const width = container.clientWidth || 0;
  const theme = getChartThemeTokens();
  const { traces, layout } = resolvePlotArgs(tracesOrBuilder, layoutOrBuilder, theme, width);

  if (!traces || traces.length === 0) {
    activeChartEntries.delete(container);
    container.replaceChildren(
      renderEmptyState('No Chart Data', 'No records were returned for this visualization.')
    );
    return false;
  }

  if (typeof window.Plotly === 'undefined') {
    activeChartEntries.delete(container);
    container.replaceChildren(
      renderEmptyState(
        'Chart Library Unavailable',
        'Plotly.js could not be loaded (offline or blocked CDN). Data remains available in the summary and tables.'
      )
    );
    return false;
  }

  const config = {
    responsive: true,
    displayModeBar: false,
  };
  window.Plotly.purge(container);
  window.Plotly.newPlot(container, traces, layout, config);
  const resizeHandle = attachChartResizeObserver(container);
  activeChartEntries.set(container, {
    tracesOrBuilder,
    layoutOrBuilder,
    config,
    resizeHandle,
  });
  return true;
}

export function updateChartsTheme() {
  if (typeof window === 'undefined' || typeof window.Plotly === 'undefined') return 0;
  const theme = getChartThemeTokens();
  let updated = 0;

  for (const [container, entry] of activeChartEntries.entries()) {
    if (!container || !container.isConnected) {
      if (entry?.resizeHandle) entry.resizeHandle.disconnect();
      activeChartEntries.delete(container);
      continue;
    }
    const width = container.clientWidth || 0;
    const { traces, layout } = resolvePlotArgs(
      entry.tracesOrBuilder,
      entry.layoutOrBuilder,
      theme,
      width
    );
    if (typeof window.Plotly.react === 'function') {
      window.Plotly.react(container, traces, layout, entry.config);
    } else {
      window.Plotly.newPlot(container, traces, layout, entry.config);
    }
    updated += 1;
  }
  return updated;
}

export function cleanupCharts() {
  if (typeof window === 'undefined' || typeof window.Plotly === 'undefined') {
    for (const entry of activeChartEntries.values()) {
      if (entry?.resizeHandle) entry.resizeHandle.disconnect();
    }
    activeChartEntries.clear();
    return;
  }
  for (const [container, entry] of activeChartEntries.entries()) {
    if (entry?.resizeHandle) entry.resizeHandle.disconnect();
    try {
      window.Plotly.purge(container);
    } catch {
      // Ignore already-detached DOM nodes
    }
  }
  activeChartEntries.clear();
}
