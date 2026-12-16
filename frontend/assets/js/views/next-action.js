/**
 * Next-Best-Action Prediction view powered by /api/next-action/*.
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
} from '../components.js';

const FEATURE_SPECS = [
  {
    group: 'Session Engagement',
    fields: [
      { key: 'step_index', label: 'Current Session Step', min: 1, max: 500, step: 1, integer: true },
      { key: 'view_count', label: 'Product Views', min: 0, max: 1000, step: 1, integer: true },
      { key: 'dwell_seconds', label: 'Dwell Time (Seconds)', min: 0, max: 86400, step: 5, integer: false },
    ],
  },
  {
    group: 'Cart & Pricing Context',
    fields: [
      { key: 'cart_count', label: 'Cart Interactions', min: 0, max: 500, step: 1, integer: true },
      { key: 'cart_size', label: 'Current Cart Size', min: 0, max: 500, step: 1, integer: true },
      {
        key: 'price_ratio',
        label: 'Price Ratio',
        min: 0.01,
        max: 1000,
        step: 0.01,
        integer: false,
        help: 'Product avg unit price / customer avg order value.',
      },
    ],
  },
  {
    group: 'Customer History & Duration',
    fields: [
      {
        key: 'previous_purchase_count',
        label: 'Previous Purchases',
        min: 0,
        max: 10000,
        step: 1,
        integer: true,
      },
      {
        key: 'session_duration',
        label: 'Session Duration (Seconds)',
        min: 0,
        max: 86400,
        step: 1,
        integer: false,
      },
    ],
  },
];

const SYNTHETIC_DISCLOSURE_TEXT =
  'The Next-Best-Action model is trained and evaluated using synthetic browsing and cart-session data. These predictions demonstrate the model\'s behavior and should not be interpreted as predictions validated on real browsing sessions.';

export function renderNextActionView() {
  const root = el('div');

  root.appendChild(
    renderPageHeader({
      title: 'Next-Best-Action Predictor',
      subtitle:
        'Estimate likely next customer session actions using the RandomForestClassifier trained on synthetic sessions.',
      badgeText: 'Synthetic Session Model',
      badgeTone: 'warning',
    })
  );

  root.appendChild(
    renderInfoBanner('Synthetic Data Disclosure', SYNTHETIC_DISCLOSURE_TEXT, 'var(--nx-warning)')
  );

  const shell = el('div');
  root.appendChild(shell);

  let presets = {};
  let isSubmitting = false;
  const inputs = {};

  async function initPresets() {
    shell.replaceChildren(renderLoadingSkeletons(3, 120));
    try {
      const data = await apiClient.getNextActionPresets();
      if (!shell.isConnected) return;
      presets = data.presets || {};
      renderFormAndResults(data.evaluation_summary);
    } catch (err) {
      if (!shell.isConnected) return;
      shell.replaceChildren(
        renderErrorState(
          'Failed to Load Next-Best-Action Presets',
          err?.message || 'Unable to load scenario presets from the backend API.',
          initPresets
        )
      );
    }
  }

  function renderFormAndResults(evalSummary) {
    shell.replaceChildren();

    if (evalSummary && evalSummary.metrics) {
      const m = evalSummary.metrics;
      const maj =
        evalSummary.majority_baseline !== null && evalSummary.majority_baseline !== undefined
          ? Number(evalSummary.majority_baseline).toFixed(4)
          : 'N/A';
      shell.appendChild(
        renderInfoBanner(
          'Offline Synthetic Benchmark (300 Held-Out Sessions)',
          `Accuracy = ${Number(m.accuracy || 0).toFixed(4)}, Macro F1 = ${Number(m.f1_macro || 0).toFixed(4)}, Majority-class baseline = ${maj}.`,
          'var(--nx-info)'
        )
      );
    }

    shell.appendChild(
      renderSectionHead(
        'Session Context Inputs',
        'Select a scenario preset or adjust the grouped session features below.'
      )
    );

    const form = el('form', { className: 'nx-card' });
    const presetNames = Object.keys(presets);

    const presetSelect = el('select', {
      className: 'nx-select',
      attrs: { id: 'nx-nba-preset' },
    });
    for (const name of presetNames) {
      presetSelect.appendChild(el('option', { text: name, attrs: { value: name } }));
    }

    const predictBtn = el('button', {
      className: 'nx-btn nx-btn-primary',
      text: 'Predict Next Best Action',
      attrs: { type: 'submit', id: 'nx-nba-submit' },
    });

    const presetBar = el('div', {
      className: 'nx-nba-preset-bar',
      children: [
        el('div', {
          className: 'nx-field',
          children: [
            el('label', {
              className: 'nx-label',
              text: 'Example Session Preset',
              attrs: { for: 'nx-nba-preset' },
            }),
            presetSelect,
          ],
        }),
        predictBtn,
      ],
    });
    form.appendChild(presetBar);
    form.appendChild(el('hr', { className: 'nx-divider' }));

    const groupsGrid = el('div', { className: 'nx-nba-groups' });
    for (const group of FEATURE_SPECS) {
      const groupCol = el('div', { className: 'nx-nba-group' });
      groupCol.appendChild(el('div', { className: 'nx-nba-group-title', text: group.group }));

      for (const field of group.fields) {
        const input = el('input', {
          className: 'nx-input',
          attrs: {
            type: 'number',
            id: `nx-nba-${field.key}`,
            name: field.key,
            min: String(field.min),
            max: String(field.max),
            step: String(field.step),
            required: 'true',
          },
        });
        inputs[field.key] = input;
        const fieldChildren = [
          el('label', {
            className: 'nx-label',
            text: `${field.label} (${field.key})`,
            attrs: { for: `nx-nba-${field.key}` },
          }),
          input,
        ];
        if (field.help) {
          fieldChildren.push(el('span', { className: 'nx-field-help', text: field.help }));
        }
        groupCol.appendChild(el('div', { className: 'nx-field', children: fieldChildren }));
      }
      groupsGrid.appendChild(groupCol);
    }
    form.appendChild(groupsGrid);
    shell.appendChild(form);

    const resultsSlot = el('div');
    resultsSlot.appendChild(
      renderEmptyState(
        'Ready for Inference',
        'Select a preset or adjust the 8 session context features above, then click Predict Next Best Action.'
      )
    );
    shell.appendChild(resultsSlot);

    function applyPreset(name) {
      const vals = presets[name];
      if (!vals) return;
      for (const [k, v] of Object.entries(vals)) {
        if (inputs[k]) inputs[k].value = String(v);
      }
    }

    if (presetNames.length > 0) {
      applyPreset(presetNames[0]);
    }
    presetSelect.addEventListener('change', () => applyPreset(presetSelect.value));

    async function runPrediction() {
      if (isSubmitting) return;

      const payload = {};
      for (const group of FEATURE_SPECS) {
        for (const field of group.fields) {
          const rawText = String(inputs[field.key].value ?? '').trim();
          if (rawText === '') {
            resultsSlot.replaceChildren(
              renderErrorState('Missing Feature Input', `${field.label} is required.`)
            );
            return;
          }
          const raw = Number(rawText);
          if (!Number.isFinite(raw)) {
            resultsSlot.replaceChildren(
              renderErrorState('Invalid Feature Input', `${field.label} must be a valid number.`)
            );
            return;
          }
          if (raw < field.min || raw > field.max) {
            resultsSlot.replaceChildren(
              renderErrorState(
                'Out-of-Range Input',
                `${field.label} must be between ${field.min} and ${field.max}.`
              )
            );
            return;
          }
          if (field.integer && !Number.isInteger(raw)) {
            resultsSlot.replaceChildren(
              renderErrorState('Integer Required', `${field.label} must be a whole number.`)
            );
            return;
          }
          payload[field.key] = raw;
        }
      }

      isSubmitting = true;
      predictBtn.disabled = true;
      predictBtn.textContent = 'Predicting…';
      resultsSlot.replaceChildren(
        renderSectionHead('Running Random Forest Inference'),
        renderLoadingSkeletons(4, 96)
      );

      try {
        const prediction = await apiClient.predictNextAction(payload);
        if (!resultsSlot.isConnected) return;
        renderPredictionResults(resultsSlot, prediction);
      } catch (err) {
        if (!resultsSlot.isConnected) return;
        resultsSlot.replaceChildren(
          renderErrorState(
            'Prediction Failed',
            err?.message || 'Unable to run Next-Best-Action inference.',
            runPrediction
          )
        );
      } finally {
        isSubmitting = false;
        predictBtn.disabled = false;
        predictBtn.textContent = 'Predict Next Best Action';
      }
    }

    form.addEventListener('submit', (evt) => {
      evt.preventDefault();
      runPrediction();
    });
  }

  initPresets();
  return root;
}

function renderPredictionResults(container, prediction) {
  const frag = document.createDocumentFragment();
  frag.appendChild(
    renderSectionHead('Prediction Results', prediction.probabilistic_disclaimer || '')
  );

  const modelInfo = prediction.model_info || {};
  const rawConf = prediction.confidence;
  const confText =
    rawConf !== null && rawConf !== undefined && Number.isFinite(Number(rawConf))
      ? `${(Number(rawConf) * 100).toFixed(1)}%`
      : 'Unavailable';

  const kpiGrid = el('div', { className: 'nx-kpi-grid' });
  kpiGrid.append(
    renderKpiCard({
      label: 'Predicted Next Action',
      value: String(prediction.predicted_action || '—'),
      accentColor: 'var(--nx-primary)',
    }),
    renderKpiCard({
      label: 'Model Confidence',
      value: confText,
      helpText: 'Highest class probability from RandomForestClassifier',
      accentColor: 'var(--nx-info)',
    }),
    renderKpiCard({
      label: 'Model Type',
      value: String(modelInfo.model_type || 'RandomForestClassifier'),
      helpText: `Trees: ${modelInfo.n_estimators ?? 'N/A'}`,
      accentColor: 'var(--nx-success)',
    }),
    renderKpiCard({
      label: 'Training Scope',
      value: 'Synthetic Sessions',
      helpText: 'Demonstrates simulated session policy',
      accentColor: 'var(--nx-warning)',
    })
  );
  frag.appendChild(kpiGrid);

  const resultsGrid = el('div', { className: 'nx-nba-results-grid' });

  const chartCard = el('section', {
    className: 'nx-chart-card',
    children: [
      el('div', {
        className: 'nx-chart-head',
        children: [
          el('div', {
            children: [
              el('div', { className: 'nx-chart-title', text: 'Predicted Action Probability Distribution' }),
              el('div', { className: 'nx-chart-subtitle', text: 'Class probabilities summing to 100%' }),
            ],
          }),
        ],
      }),
    ],
  });
  const chartCanvas = el('div', { className: 'nx-chart-canvas' });
  chartCard.appendChild(chartCanvas);

  const infoCard = el('section', { className: 'nx-card' });
  infoCard.appendChild(renderBadge('Suggested Intervention', 'success'));
  infoCard.appendChild(
    el('div', {
      className: 'nx-nba-intervention',
      text: prediction.recommended_intervention || 'No intervention returned.',
    })
  );
  if (rawConf !== null && rawConf !== undefined && Number.isFinite(Number(rawConf))) {
    const pct = Math.max(0, Math.min(100, Number(rawConf) * 100));
    const meterFill = el('div', { className: 'nx-meter-fill' });
    meterFill.style.width = `${pct.toFixed(1)}%`;
    infoCard.appendChild(
      el('div', {
        className: 'nx-meter',
        attrs: { role: 'progressbar', 'aria-valuenow': pct.toFixed(1), 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-label': 'Prediction confidence' },
        children: [meterFill],
      })
    );
  }
  infoCard.appendChild(el('hr', { className: 'nx-divider' }));
  infoCard.appendChild(
    el('p', {
      className: 'nx-field-help',
      text: `Given the entered session context, the classifier estimates "${prediction.predicted_action}" as the most likely next step (${confText} estimated probability).`,
    })
  );

  const metaDetails = el('details', { className: 'nx-details' });
  metaDetails.appendChild(el('summary', { text: 'Session Context & Model Metadata' }));
  metaDetails.appendChild(
    el('pre', {
      className: 'nx-nba-json',
      text: JSON.stringify(
        {
          input_features: prediction.input_features,
          model_info: modelInfo,
        },
        null,
        2
      ),
    })
  );
  infoCard.appendChild(metaDetails);

  resultsGrid.append(chartCard, infoCard);
  frag.appendChild(resultsGrid);
  container.replaceChildren(frag);

  const ranked = Array.isArray(prediction.probabilities_ranked)
    ? [...prediction.probabilities_ranked]
        .filter(
          (r) =>
            r &&
            r.probability !== null &&
            r.probability !== undefined &&
            Number.isFinite(Number(r.probability))
        )
        .reverse()
    : [];
  renderPlotlyChart(
    chartCanvas,
    ranked.length
      ? (theme) => [
          {
            x: ranked.map((r) => Number(r.probability)),
            y: ranked.map((r) => r.action),
            type: 'bar',
            orientation: 'h',
            marker: { color: theme.palette[0] },
            text: ranked.map((r) => `${(Number(r.probability) * 100).toFixed(1)}%`),
            textposition: 'outside',
            hovertemplate: '%{y}: %{x:.1%}<extra></extra>',
          },
        ]
      : [],
    {
      showlegend: false,
      bargap: 0.3,
      height: 360,
      margin: { l: 164, r: 58, t: 24, b: 48 },
      xaxis: { title: 'Probability', range: [0, 1.18], tickformat: '.0%', automargin: true },
      yaxis: { title: '', automargin: true },
    }
  );
}
