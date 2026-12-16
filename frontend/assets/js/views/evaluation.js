/**
 * Model Evaluation & Diagnostics view powered by /api/evaluation/*.
 */

import { apiClient } from '../api.js';
import { renderPlotlyChart } from '../charts.js';
import {
  el,
  renderBadge,
  renderEmptyState,
  renderErrorState,
  renderInfoBanner,
  renderKpiCard,
  renderLoadingSkeletons,
  renderPageHeader,
  renderSectionHead,
  renderTable,
} from '../components.js';

const intFmt = new Intl.NumberFormat('en-US');

function fmtNum(val, digits = 4) {
  if (val === null || val === undefined) return 'N/A';
  const num = Number(val);
  return Number.isFinite(num) ? num.toFixed(digits) : 'N/A';
}

export function renderEvaluationView() {
  const root = el('div');

  root.appendChild(
    renderPageHeader({
      title: 'Model Evaluation & Diagnostics',
      subtitle:
        'Offline chronological ranking evaluation (Real UCI) and simulated-session classification diagnostics (Synthetic).',
      badgeText: 'Strict Real vs. Synthetic Separation',
      badgeTone: 'primary',
    })
  );

  const recSection = el('section', { className: 'nx-eval-section' });
  const nbaSection = el('section', { className: 'nx-eval-section' });
  const limSection = el('section', { className: 'nx-eval-section' });
  root.append(recSection, el('hr', { className: 'nx-divider' }), nbaSection, limSection);

  async function loadRec() {
    recSection.replaceChildren(
      el('div', {
        className: 'nx-eval-scope-row',
        children: [renderBadge('Real UCI Transactions', 'success')],
      }),
      renderSectionHead(
        '1. Recommendation Model Comparison (Real UCI Transactions)',
        'Evaluated strictly on held-out chronological UCI purchases. Never combined with synthetic session scores.'
      ),
      renderLoadingSkeletons(4, 100)
    );

    try {
      const recEval = await apiClient.getRecommendationEvaluation();
      if (!recSection.isConnected) return;
      renderRecSection(recSection, recEval);
    } catch (err) {
      if (!recSection.isConnected) return;
      recSection.replaceChildren(
        el('div', {
          className: 'nx-eval-scope-row',
          children: [renderBadge('Real UCI Transactions', 'success')],
        }),
        renderSectionHead('1. Recommendation Model Comparison (Real UCI Transactions)'),
        renderErrorState(
          'Recommendation Evaluation Unavailable',
          err?.message || 'Unable to load recommendation evaluation report.',
          loadRec
        )
      );
    }
  }

  async function loadNba() {
    nbaSection.replaceChildren(
      el('div', {
        className: 'nx-eval-scope-row',
        children: [renderBadge('Synthetic Sessions Only', 'warning')],
      }),
      renderSectionHead(
        '2. Next-Best-Action Classification (Synthetic Sessions Only)',
        'Evaluated exclusively on simulated sessions (is_synthetic=True). Not comparable to real UCI ranking metrics.'
      ),
      renderLoadingSkeletons(4, 100)
    );

    try {
      const nbaEval = await apiClient.getNextActionEvaluation();
      if (!nbaSection.isConnected) return;
      renderNbaSection(nbaSection, limSection, nbaEval);
    } catch (err) {
      if (!nbaSection.isConnected) return;
      nbaSection.replaceChildren(
        el('div', {
          className: 'nx-eval-scope-row',
          children: [renderBadge('Synthetic Sessions Only', 'warning')],
        }),
        renderSectionHead('2. Next-Best-Action Classification (Synthetic Sessions Only)'),
        renderErrorState(
          'Next-Best-Action Evaluation Unavailable',
          err?.message || 'Unable to load Next-Best-Action evaluation report.',
          loadNba
        )
      );
      renderLimitationsSection(limSection, null);
    }
  }

  loadRec();
  loadNba();
  return root;
}

function renderRecSection(container, recEval) {
  const frag = document.createDocumentFragment();
  frag.appendChild(
    el('div', {
      className: 'nx-eval-scope-row',
      children: [renderBadge('Real UCI Transactions', 'success')],
    })
  );
  frag.appendChild(
    renderSectionHead(
      '1. Recommendation Model Comparison (Real UCI Transactions)',
      'Evaluated strictly on held-out chronological UCI purchases. Never combined with synthetic session scores.'
    )
  );

  const results = Array.isArray(recEval.results) ? recEval.results : [];
  if (results.length === 0) {
    frag.appendChild(renderEmptyState('No Evaluation Results', 'Recommendation evaluation report has no rows.'));
    container.replaceChildren(frag);
    return;
  }

  const best = recEval.best_by_metric || {};
  const evalCfg = recEval.evaluation_config || {};
  const splitInfo = recEval.split_info || {};
  const svdRecon = recEval.svd_reconstruction_metrics;
  const kVal = best?.ndcg_at_k?.k ?? results[0]?.k ?? 10;

  const kpiGrid = el('div', { className: 'nx-kpi-grid' });
  kpiGrid.append(
    renderKpiCard({
      label: `Best Precision@${kVal}`,
      value: best.precision_at_k
        ? `${best.precision_at_k.model} (${fmtNum(best.precision_at_k.value)})`
        : 'N/A',
      accentColor: 'var(--nx-primary)',
    }),
    renderKpiCard({
      label: `Best Recall@${kVal}`,
      value: best.recall_at_k
        ? `${best.recall_at_k.model} (${fmtNum(best.recall_at_k.value)})`
        : 'N/A',
      accentColor: 'var(--nx-info)',
    }),
    renderKpiCard({
      label: `Best NDCG@${kVal}`,
      value: best.ndcg_at_k
        ? `${best.ndcg_at_k.model} (${fmtNum(best.ndcg_at_k.value)})`
        : 'N/A',
      accentColor: 'var(--nx-success)',
    }),
    renderKpiCard({
      label: 'Evaluated Customers',
      value: intFmt.format(evalCfg.evaluated_customers ?? 0),
      helpText: `Excluded (no novel test items): ${intFmt.format(evalCfg.excluded_customers_no_new_items ?? 0)}`,
      accentColor: 'var(--nx-warning)',
    })
  );
  frag.appendChild(kpiGrid);

  const splitGrid = el('div', { className: 'nx-eval-split' });
  const chartCard = el('section', {
    className: 'nx-chart-card',
    children: [
      el('div', {
        className: 'nx-chart-head',
        children: [
          el('div', {
            className: 'nx-chart-title',
            text: `Offline Recommendation Ranking Metrics (K=${kVal})`,
          }),
        ],
      }),
    ],
  });
  const chartCanvas = el('div', { className: 'nx-chart-canvas' });
  chartCard.appendChild(chartCanvas);

  const tableSide = el('div');
  tableSide.appendChild(
    renderTable({
      columns: [
        { key: 'model', label: 'Model' },
        { key: 'precision_at_k', label: `Precision@${kVal}`, numeric: true, format: (v) => fmtNum(v) },
        { key: 'recall_at_k', label: `Recall@${kVal}`, numeric: true, format: (v) => fmtNum(v) },
        { key: 'ndcg_at_k', label: `NDCG@${kVal}`, numeric: true, format: (v) => fmtNum(v) },
        {
          key: 'evaluated_customers',
          label: 'Customers',
          numeric: true,
          format: (v) => intFmt.format(v ?? 0),
        },
      ],
      rows: results,
    })
  );

  if (svdRecon) {
    const svdWrap = el('div', { attrs: { style: 'margin-top: 12px;' } });
    svdWrap.appendChild(
      renderInfoBanner(
        'TruncatedSVD Reconstruction (Training Only)',
        `MAE = ${fmtNum(svdRecon.svd_reconstruction_mae)}, RMSE = ${fmtNum(svdRecon.svd_reconstruction_rmse)}. Measures reconstruction of observed log1p(purchase_frequency) entries, not future purchase prediction error.`,
        'var(--nx-primary)'
      )
    );
    tableSide.appendChild(svdWrap);
  }

  splitGrid.append(chartCard, tableSide);
  frag.appendChild(splitGrid);

  // Methodology Card
  frag.appendChild(renderSectionHead('Recommendation Evaluation Methodology'));
  const methodCard = el('div', { className: 'nx-card' });
  const methodGrid = el('div', { className: 'nx-eval-method-grid' });

  const leftList = el('ul', {
    className: 'nx-eval-list',
    children: [
      el('li', {
        text: `Chronological Split: Invoices sorted by InvoiceDate with cutoff at ${splitInfo.cutoff_date || 'N/A'}.`,
      }),
      el('li', {
        text: `Whole-Invoice Integrity: ${intFmt.format(splitInfo.train_invoices ?? 0)} train invoices (${intFmt.format(splitInfo.train_rows ?? 0)} rows) and ${intFmt.format(splitInfo.test_invoices ?? 0)} test invoices (${intFmt.format(splitInfo.test_rows ?? 0)} rows).`,
      }),
      el('li', {
        text: 'Training-Only Fitting: Popularity, Item-CF, TruncatedSVD, and TF-IDF vocabularies are fitted strictly on training-period transactions.',
      }),
    ],
  });
  const rightList = el('ul', {
    className: 'nx-eval-list',
    children: [
      el('li', {
        text: `Novel-Item Evaluation: Ground truth is held-out test products not previously bought in training (${intFmt.format(evalCfg.excluded_customers_no_new_items ?? 0)} repeat-only customers excluded).`,
      }),
      el('li', {
        text: `Warm vs. Cold-Start: Evaluates ${intFmt.format(evalCfg.evaluated_customers ?? 0)} eligible test customers; unseen users fall back to Popularity/Content.`,
      }),
      el('li', {
        text: 'Business Caveat: Offline ranking metrics measure historical purchase prediction, not proven live conversion lift.',
      }),
    ],
  });

  methodGrid.append(leftList, rightList);
  methodCard.appendChild(methodGrid);
  frag.appendChild(methodCard);

  container.replaceChildren(frag);

  renderPlotlyChart(
    chartCanvas,
    (theme) => [
      {
        name: `Precision@${kVal}`,
        x: results.map((r) => r.model),
        y: results.map((r) => r.precision_at_k),
        type: 'bar',
        marker: { color: theme.palette[0] },
      },
      {
        name: `Recall@${kVal}`,
        x: results.map((r) => r.model),
        y: results.map((r) => r.recall_at_k),
        type: 'bar',
        marker: { color: theme.palette[1] },
      },
      {
        name: `NDCG@${kVal}`,
        x: results.map((r) => r.model),
        y: results.map((r) => r.ndcg_at_k),
        type: 'bar',
        marker: { color: theme.palette[2] },
      },
    ],
    {
      barmode: 'group',
      bargap: 0.24,
      xaxis: { title: 'Model' },
      yaxis: { title: 'Score' },
    }
  );
}

function renderNbaSection(container, limContainer, nbaEval) {
  const frag = document.createDocumentFragment();
  frag.appendChild(
    el('div', {
      className: 'nx-eval-scope-row',
      children: [renderBadge('Synthetic Sessions Only', 'warning')],
    })
  );
  frag.appendChild(
    renderSectionHead(
      '2. Next-Best-Action Classification (Synthetic Sessions Only)',
      'Evaluated exclusively on simulated sessions (is_synthetic=True). Not comparable to real UCI ranking metrics.'
    )
  );
  frag.appendChild(
    renderInfoBanner(
      'Synthetic Data Disclosure',
      'The UCI Online Retail dataset has no browsing or cart events. This RandomForestClassifier was trained and evaluated solely on simulated sessions (synthetic_sessions.csv, is_synthetic=True) using session-grouped splitting.',
      'var(--nx-warning)'
    )
  );

  const m = nbaEval.metrics || {};
  const maj = nbaEval.majority_baseline;
  const nbaSplit = nbaEval.split_info || {};

  const kpiGrid = el('div', { className: 'nx-kpi-grid' });
  kpiGrid.append(
    renderKpiCard({
      label: 'Accuracy (Synthetic)',
      value: fmtNum(m.accuracy),
      accentColor: 'var(--nx-primary)',
    }),
    renderKpiCard({
      label: 'Macro F1',
      value: fmtNum(m.f1_macro),
      helpText: `P: ${fmtNum(m.precision_macro)} | R: ${fmtNum(m.recall_macro)}`,
      accentColor: 'var(--nx-info)',
    }),
    renderKpiCard({
      label: 'Weighted F1',
      value: fmtNum(m.f1_weighted),
      helpText: `P: ${fmtNum(m.precision_weighted)} | R: ${fmtNum(m.recall_weighted)}`,
      accentColor: 'var(--nx-success)',
    }),
    renderKpiCard({
      label: 'Majority-Class Baseline',
      value: fmtNum(maj),
      helpText: `Train / Test sessions: ${intFmt.format(nbaSplit.train_sessions ?? 0)} / ${intFmt.format(nbaSplit.test_sessions ?? 0)}`,
      accentColor: 'var(--nx-warning)',
    })
  );
  frag.appendChild(kpiGrid);

  const splitGrid = el('div', { className: 'nx-eval-split' });
  const cmCard = el('section', {
    className: 'nx-chart-card',
    children: [
      el('div', {
        className: 'nx-chart-head',
        children: [
          el('div', {
            className: 'nx-chart-title',
            text: `Next-Action Confusion Matrix (${intFmt.format(nbaSplit.test_sessions ?? 0)} Held-Out Synthetic Sessions)`,
          }),
        ],
      }),
    ],
  });
  const cmCanvas = el('div', { className: 'nx-chart-canvas' });
  cmCard.appendChild(cmCanvas);

  const perClass = Array.isArray(nbaEval.per_class_metrics) ? nbaEval.per_class_metrics : [];
  const clsSide = el('div');
  if (perClass.length > 0) {
    clsSide.appendChild(
      renderTable({
        columns: [
          { key: 'action', label: 'Action' },
          { key: 'precision', label: 'Precision', numeric: true, format: (v) => fmtNum(v) },
          { key: 'recall', label: 'Recall', numeric: true, format: (v) => fmtNum(v) },
          { key: 'f1_score', label: 'F1-Score', numeric: true, format: (v) => fmtNum(v) },
          { key: 'support', label: 'Support', numeric: true, format: (v) => intFmt.format(v ?? 0) },
        ],
        rows: perClass,
      })
    );
  } else {
    clsSide.appendChild(renderEmptyState('No Per-Class Metrics', 'Classification report rows are unavailable.'));
  }

  splitGrid.append(cmCard, clsSide);
  frag.appendChild(splitGrid);
  container.replaceChildren(frag);

  const cm = nbaEval.confusion_matrix || {};
  const labels = Array.isArray(cm.labels) ? cm.labels : [];
  const matrix = Array.isArray(cm.matrix) ? cm.matrix : [];

  if (labels.length > 0 && matrix.length === labels.length) {
    const flatVals = matrix.flat().map((v) => (Number.isFinite(Number(v)) ? Number(v) : 0));
    const maxVal = flatVals.length > 0 ? Math.max(...flatVals) : 0;
    const threshold = maxVal > 0 ? maxVal * 0.55 : 1;

    renderPlotlyChart(
      cmCanvas,
      (theme) => [
        {
          z: matrix,
          x: labels,
          y: labels,
          type: 'heatmap',
          colorscale: [
            [0, theme.heatmapLow],
            [0.5, theme.heatmapMid],
            [1, theme.heatmapHigh],
          ],
          hovertemplate: 'Actual: %{y}<br>Predicted: %{x}<br>Count: %{z}<extra></extra>',
        },
      ],
      (theme) => {
        const annotations = [];
        for (let i = 0; i < labels.length; i += 1) {
          for (let j = 0; j < labels.length; j += 1) {
            const val = matrix[i]?.[j] ?? 0;
            const numVal = Number.isFinite(Number(val)) ? Number(val) : 0;
            annotations.push({
              x: labels[j],
              y: labels[i],
              text: String(val),
              showarrow: false,
              font: {
                color:
                  maxVal > 0 && numVal > threshold
                    ? theme.heatmapTextHigh
                    : theme.heatmapTextLow,
                size: 12,
              },
            });
          }
        }
        return {
          margin: { l: 148, r: 24, t: 20, b: 86 },
          xaxis: { title: 'Predicted Action', tickangle: -22, automargin: true },
          yaxis: { title: 'Actual Action', autorange: 'reversed', automargin: true },
          annotations,
        };
      }
    );
  } else {
    cmCanvas.replaceChildren(renderEmptyState('No Confusion Matrix', 'Confusion matrix data is empty.'));
  }

  renderLimitationsSection(limContainer, nbaEval);
}

function renderLimitationsSection(container, nbaEval) {
  const m = nbaEval?.metrics || {};
  const maj = nbaEval?.majority_baseline;
  let liftText =
    'On simulated sessions, the Random Forest reflects the stochasticity of the synthetic session transition policy.';
  if (
    m.accuracy !== undefined &&
    maj !== null &&
    maj !== undefined &&
    Number.isFinite(Number(m.accuracy)) &&
    Number.isFinite(Number(maj))
  ) {
    const diff = Number(m.accuracy) - Number(maj);
    liftText = `On simulated sessions, the Random Forest achieves ${Number(m.accuracy).toFixed(4)} accuracy vs. a ${Number(maj).toFixed(4)} majority-class baseline (${diff >= 0 ? '+' : ''}${diff.toFixed(4)}), reflecting high stochasticity in the synthetic transition policy.`;
  }

  const card = el('div', { className: 'nx-card' });
  card.appendChild(
    el('ul', {
      className: 'nx-eval-list',
      children: [
        el('li', { text: `Modest Next-Action Lift: ${liftText}` }),
        el('li', {
          text: 'Different Tasks, Separate Metrics: Recommendation ranking (Precision@K, Recall@K, NDCG@K on real UCI purchases) and Next-Action multi-class classification (Accuracy, F1, confusion matrix on synthetic sessions) measure distinct tasks and are never combined.',
        }),
        el('li', {
          text: 'Synthetic Browsing Limitations: Simulated dwell time, cart counts, and transitions demonstrate the Next-Best-Action pipeline architecture without claiming validated real-world browsing prediction.',
        }),
        el('li', {
          text: 'Offline vs. Live A/B: Real-world business impact can only be measured via randomized live A/B experiments, not offline metrics.',
        }),
      ],
    })
  );

  container.replaceChildren(
    renderSectionHead('3. Model Limitations & Interpretation'),
    card
  );
}
