/**
 * A/B Testing & Experimentation view powered by /api/experiments*.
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
  showToast,
} from '../components.js';

const intFmt = new Intl.NumberFormat('en-US');

const AB_DISCLOSURE =
  'Demo API events are server-enforced synthetic records (is_synthetic=True) and do not represent real customer behavior. Client-submitted purchase revenue is unverified demonstration data. Statistical significance on small or synthetic samples does not prove real-world causality.';

function formatPct(val) {
  const num = Number(val);
  return Number.isFinite(num) ? `${(num * 100).toFixed(2)}%` : '—';
}

function formatGBP(val) {
  const num = Number(val);
  return Number.isFinite(num) ? `£${num.toFixed(2)}` : '—';
}

export function renderAbTestingView() {
  const root = el('div');

  root.appendChild(
    renderPageHeader({
      title: 'A/B Testing & Experimentation',
      subtitle:
        'SQLite-persisted sticky variant assignments, funnel tracking, and two-proportion significance tests.',
      badgeText: 'Persistent SQLite Experiments',
      badgeTone: 'primary',
    })
  );

  root.appendChild(renderInfoBanner('Synthetic Demo & Statistical Disclosure', AB_DISCLOSURE, 'var(--nx-warning)'));

  const shell = el('div');
  root.appendChild(shell);

  let selectedInspectExp = '';
  let scopeFilter = 'true';
  let resultsSeq = 0;

  async function loadAll() {
    shell.replaceChildren(renderLoadingSkeletons(4, 100));
    try {
      const data = await apiClient.getExperiments();
      if (!shell.isConnected) return;
      renderWorkspace(data);
    } catch (err) {
      if (!shell.isConnected) return;
      shell.replaceChildren(
        renderErrorState(
          'Failed to Query A/B Testing API',
          err?.message || 'Unable to load experiments.',
          loadAll
        )
      );
    }
  }

  function renderWorkspace(data) {
    shell.replaceChildren();
    const overview = data.overview || {};
    const experiments = Array.isArray(data.experiments) ? data.experiments : [];
    const forcedEnabled = Boolean(data.forced_variant_enabled);

    // Overview KPIs
    shell.appendChild(
      renderSectionHead(
        'Experiment Overview',
        'Live counts queried directly from SQLite (experiments, ab_assignments, events).'
      )
    );
    const kpiGrid = el('div', { className: 'nx-kpi-grid' });
    kpiGrid.append(
      renderKpiCard({
        label: 'Total Experiments',
        value: intFmt.format(overview.total_experiments ?? 0),
        accentColor: 'var(--nx-primary)',
      }),
      renderKpiCard({
        label: 'Active Experiments',
        value: intFmt.format(overview.active_experiments ?? 0),
        accentColor: 'var(--nx-success)',
      }),
      renderKpiCard({
        label: 'Assigned Customers',
        value: intFmt.format(overview.total_assignments ?? 0),
        accentColor: 'var(--nx-info)',
      }),
      renderKpiCard({
        label: 'Recorded A/B Events',
        value: intFmt.format(overview.total_ab_events ?? 0),
        helpText: `Synthetic: ${intFmt.format(overview.synthetic_ab_events ?? 0)} | Real: ${intFmt.format(overview.real_ab_events ?? 0)}`,
        accentColor: 'var(--nx-warning)',
      })
    );
    shell.appendChild(kpiGrid);

    // Create & Assign Forms
    const formsGrid = el('div', { className: 'nx-ab-forms' });

    // Create Experiment Form
    const createCard = el('section', { className: 'nx-card' });
    createCard.appendChild(
      renderSectionHead(
        'Create Experiment',
        'Uses deterministic 50/50 SHA-256 hash bucketing across the defined variants.'
      )
    );
    const createForm = el('form', { className: 'nx-ab-form-stack' });
    const expNameInp = el('input', {
      className: 'nx-input',
      attrs: { type: 'text', id: 'nx-ab-name', placeholder: 'e.g., hybrid_vs_popularity_v1', required: 'true' },
    });
    const expDescInp = el('input', {
      className: 'nx-input',
      attrs: {
        type: 'text',
        id: 'nx-ab-desc',
        value: 'Control (Popularity Baseline) vs Treatment (Hybrid Recommender)',
      },
    });
    const ctrlInp = el('input', {
      className: 'nx-input',
      attrs: { type: 'text', id: 'nx-ab-ctrl', value: 'control', required: 'true' },
    });
    const treatInp = el('input', {
      className: 'nx-input',
      attrs: { type: 'text', id: 'nx-ab-treat', value: 'treatment', required: 'true' },
    });
    const createBtn = el('button', {
      className: 'nx-btn nx-btn-primary',
      text: 'Create & Activate Experiment',
      attrs: { type: 'submit', id: 'nx-ab-create-btn' },
    });
    const createStatus = el('div');

    createForm.append(
      el('div', {
        className: 'nx-field',
        children: [
          el('label', { className: 'nx-label', text: 'Experiment Name', attrs: { for: 'nx-ab-name' } }),
          expNameInp,
        ],
      }),
      el('div', {
        className: 'nx-field',
        children: [
          el('label', { className: 'nx-label', text: 'Description', attrs: { for: 'nx-ab-desc' } }),
          expDescInp,
        ],
      }),
      el('div', {
        className: 'nx-ab-two-col',
        children: [
          el('div', {
            className: 'nx-field',
            children: [
              el('label', { className: 'nx-label', text: 'Control Variant', attrs: { for: 'nx-ab-ctrl' } }),
              ctrlInp,
            ],
          }),
          el('div', {
            className: 'nx-field',
            children: [
              el('label', { className: 'nx-label', text: 'Treatment Variant', attrs: { for: 'nx-ab-treat' } }),
              treatInp,
            ],
          }),
        ],
      }),
      createBtn,
      createStatus
    );
    createCard.appendChild(createForm);

    // Assign Variant Form
    const assignCard = el('section', { className: 'nx-card' });
    assignCard.appendChild(
      renderSectionHead(
        'Customer Variant Assignment',
        'Sticky assignment: the same customer always receives the same variant per experiment.'
      )
    );

    if (experiments.length === 0) {
      assignCard.appendChild(
        renderEmptyState('No Experiments Yet', 'Create an experiment on the left to assign customers.')
      );
      formsGrid.append(createCard, assignCard);
      shell.appendChild(formsGrid);
    } else {
      const assignForm = el('form', { className: 'nx-ab-form-stack' });
      const assignExpSel = el('select', { className: 'nx-select', attrs: { id: 'nx-ab-assign-exp' } });
      for (const exp of experiments) {
        assignExpSel.appendChild(el('option', { text: exp.experiment_name, attrs: { value: exp.experiment_name } }));
      }
      const assignCidInp = el('input', {
        className: 'nx-input',
        attrs: { type: 'text', id: 'nx-ab-assign-cid', value: 'SYN_CUST_0001', required: 'true' },
      });
      const assignBtn = el('button', {
        className: 'nx-btn nx-btn-primary',
        text: 'Assign / Lookup Variant',
        attrs: { type: 'submit', id: 'nx-ab-assign-btn' },
      });
      const assignStatus = el('div');

      assignForm.append(
        el('div', {
          className: 'nx-field',
          children: [
            el('label', { className: 'nx-label', text: 'Experiment', attrs: { for: 'nx-ab-assign-exp' } }),
            assignExpSel,
          ],
        }),
        el('div', {
          className: 'nx-field',
          children: [
            el('label', { className: 'nx-label', text: 'Customer ID', attrs: { for: 'nx-ab-assign-cid' } }),
            assignCidInp,
          ],
        })
      );

      let forcedSel = null;
      if (forcedEnabled) {
        forcedSel = el('select', { className: 'nx-select', attrs: { id: 'nx-ab-forced' } });
        const populateForced = () => {
          forcedSel.replaceChildren(
            el('option', { text: 'Deterministic SHA-256 (Recommended)', attrs: { value: '' } })
          );
          const cur = experiments.find((e) => e.experiment_name === assignExpSel.value);
          for (const v of cur?.variants || []) {
            forcedSel.appendChild(el('option', { text: v, attrs: { value: v } }));
          }
        };
        populateForced();
        assignExpSel.addEventListener('change', populateForced);
        assignForm.appendChild(
          el('div', {
            className: 'nx-field',
            children: [
              el('label', { className: 'nx-label', text: 'Demo Override Variant', attrs: { for: 'nx-ab-forced' } }),
              forcedSel,
            ],
          })
        );
      }

      assignForm.append(assignBtn, assignStatus);
      assignCard.appendChild(assignForm);
      formsGrid.append(createCard, assignCard);
      shell.appendChild(formsGrid);

      assignForm.addEventListener('submit', async (evt) => {
        evt.preventDefault();
        if (assignBtn.disabled) return;
        assignBtn.disabled = true;
        assignStatus.replaceChildren();
        try {
          const payload = {
            experiment_name: assignExpSel.value,
            customer_id: assignCidInp.value.trim(),
            forced_variant: forcedSel && forcedSel.value ? forcedSel.value : null,
          };
          const res = await apiClient.assignExperimentVariant(payload);
          if (!assignStatus.isConnected) return;
          const tag = res.was_existing ? 'Existing Sticky Assignment' : 'New Assignment Created';
          assignStatus.replaceChildren(
            renderInfoBanner(
              tag,
              `Customer ${res.customer_id} -> Variant "${res.variant}" (assigned ${res.assigned_at}).`,
              'var(--nx-success)'
            )
          );
          showToast(`${tag}: ${res.variant}`);
          loadAll();
        } catch (err) {
          if (!assignStatus.isConnected) return;
          assignStatus.replaceChildren(
            renderErrorState('Assignment Failed', err?.message || 'Unable to assign variant.')
          );
        } finally {
          assignBtn.disabled = false;
        }
      });

      // Demo Event Logging Form (Server-enforced is_synthetic=True)
      shell.appendChild(
        renderSectionHead(
          'Demonstration Funnel Event Logging',
          'Requires prior variant assignment and an impression before clicks, cart additions, or purchases. Demo API events are always marked synthetic.'
        )
      );
      const logCard = el('section', { className: 'nx-card' });
      const logForm = el('form', { className: 'nx-ab-form-stack' });
      const logGrid = el('div', { className: 'nx-ab-event-grid' });

      const logExpSel = el('select', { className: 'nx-select', attrs: { id: 'nx-ab-log-exp' } });
      for (const exp of experiments) {
        logExpSel.appendChild(el('option', { text: exp.experiment_name, attrs: { value: exp.experiment_name } }));
      }
      const logCidInp = el('input', {
        className: 'nx-input',
        attrs: { type: 'text', id: 'nx-ab-log-cid', value: 'SYN_CUST_0001', required: 'true' },
      });
      const logTypeSel = el('select', { className: 'nx-select', attrs: { id: 'nx-ab-log-type' } });
      for (const t of ['impression', 'click', 'add_to_cart', 'purchase']) {
        logTypeSel.appendChild(el('option', { text: t, attrs: { value: t } }));
      }
      const logRevInp = el('input', {
        className: 'nx-input',
        attrs: { type: 'number', id: 'nx-ab-log-rev', value: '0', min: '0', step: '0.5', disabled: 'true' },
      });
      const logSessInp = el('input', {
        className: 'nx-input',
        attrs: { type: 'text', id: 'nx-ab-log-sess', value: 'SYNTH_DEMO_001' },
      });
      const logStockInp = el('input', {
        className: 'nx-input',
        attrs: { type: 'text', id: 'nx-ab-log-stock', value: '85123A' },
      });
      const logBtn = el('button', {
        className: 'nx-btn nx-btn-primary',
        text: 'Log Synthetic Event',
        attrs: { type: 'submit', id: 'nx-ab-log-btn' },
      });
      const logStatus = el('div');

      logTypeSel.addEventListener('change', () => {
        const isPurchase = logTypeSel.value === 'purchase';
        logRevInp.disabled = !isPurchase;
        if (!isPurchase) logRevInp.value = '0';
      });

      logGrid.append(
        el('div', {
          className: 'nx-field',
          children: [
            el('label', { className: 'nx-label', text: 'Experiment', attrs: { for: 'nx-ab-log-exp' } }),
            logExpSel,
          ],
        }),
        el('div', {
          className: 'nx-field',
          children: [
            el('label', { className: 'nx-label', text: 'Assigned Customer ID', attrs: { for: 'nx-ab-log-cid' } }),
            logCidInp,
          ],
        }),
        el('div', {
          className: 'nx-field',
          children: [
            el('label', { className: 'nx-label', text: 'Event Type', attrs: { for: 'nx-ab-log-type' } }),
            logTypeSel,
          ],
        }),
        el('div', {
          className: 'nx-field',
          children: [
            el('label', {
              className: 'nx-label',
              text: 'Unverified Demo Revenue (£)',
              attrs: { for: 'nx-ab-log-rev' },
            }),
            logRevInp,
          ],
        }),
        el('div', {
          className: 'nx-field',
          children: [
            el('label', { className: 'nx-label', text: 'Session ID (Optional)', attrs: { for: 'nx-ab-log-sess' } }),
            logSessInp,
          ],
        }),
        el('div', {
          className: 'nx-field',
          children: [
            el('label', { className: 'nx-label', text: 'StockCode (Optional)', attrs: { for: 'nx-ab-log-stock' } }),
            logStockInp,
          ],
        })
      );

      const logFooter = el('div', {
        className: 'nx-ab-event-footer',
        children: [
          renderBadge('is_synthetic = true (Server Enforced)', 'warning'),
          logBtn,
        ],
      });

      logForm.append(logGrid, logFooter, logStatus);
      logCard.appendChild(logForm);
      shell.appendChild(logCard);

      // Results & Statistical Analysis
      shell.appendChild(
        renderSectionHead(
          'Experiment Performance & Statistical Analysis',
          'All funnel rates use unique exposed customers (logged impressions) as the denominator.'
        )
      );

      const filterCard = el('section', { className: 'nx-card' });
      const filterBar = el('div', { className: 'nx-ab-filter-bar' });
      const filterControls = el('div', { className: 'nx-ab-filter-controls' });

      const inspectSel = el('select', { className: 'nx-select', attrs: { id: 'nx-ab-inspect-exp' } });
      for (const exp of experiments) {
        const opt = el('option', { text: exp.experiment_name, attrs: { value: exp.experiment_name } });
        if (exp.experiment_name === selectedInspectExp) opt.selected = true;
        inspectSel.appendChild(opt);
      }
      if (!selectedInspectExp || !experiments.some((e) => e.experiment_name === selectedInspectExp)) {
        selectedInspectExp = experiments[0].experiment_name;
        inspectSel.value = selectedInspectExp;
      }

      const scopeSel = el('select', { className: 'nx-select', attrs: { id: 'nx-ab-scope' } });
      for (const [val, lbl] of [
        ['true', 'Synthetic Demo Events (is_synthetic=True)'],
        ['false', 'Real Events (is_synthetic=False)'],
        ['all', 'All Logged Events'],
      ]) {
        const opt = el('option', { text: lbl, attrs: { value: val } });
        if (val === scopeFilter) opt.selected = true;
        scopeSel.appendChild(opt);
      }

      filterControls.append(
        el('div', {
          className: 'nx-field',
          children: [
            el('label', { className: 'nx-label', text: 'Inspect Experiment', attrs: { for: 'nx-ab-inspect-exp' } }),
            inspectSel,
          ],
        }),
        el('div', {
          className: 'nx-field',
          children: [
            el('label', { className: 'nx-label', text: 'Telemetry Scope', attrs: { for: 'nx-ab-scope' } }),
            scopeSel,
          ],
        })
      );

      const scopeBadgeSlot = el('div');
      filterBar.append(filterControls, scopeBadgeSlot);
      filterCard.appendChild(filterBar);
      shell.appendChild(filterCard);

      const resultsSlot = el('div');
      shell.appendChild(resultsSlot);

      async function loadResults() {
        const seq = ++resultsSeq;
        selectedInspectExp = inspectSel.value;
        scopeFilter = scopeSel.value;

        scopeBadgeSlot.replaceChildren(
          scopeFilter === 'true'
            ? renderBadge('Synthetic Telemetry', 'warning')
            : scopeFilter === 'false'
              ? renderBadge('Real Telemetry', 'success')
              : renderBadge('Combined Scope', 'neutral')
        );

        resultsSlot.replaceChildren(renderLoadingSkeletons(4, 100));
        try {
          const res = await apiClient.getExperimentResults(selectedInspectExp, scopeFilter);
          if (seq !== resultsSeq || !resultsSlot.isConnected) return;
          renderExperimentResults(resultsSlot, res);
        } catch (err) {
          if (seq !== resultsSeq || !resultsSlot.isConnected) return;
          resultsSlot.replaceChildren(
            renderErrorState(
              'Failed to Compute Experiment Metrics',
              err?.message || 'Unable to load experiment results.',
              loadResults
            )
          );
        }
      }

      inspectSel.addEventListener('change', loadResults);
      scopeSel.addEventListener('change', loadResults);

      logForm.addEventListener('submit', async (evt) => {
        evt.preventDefault();
        if (logBtn.disabled) return;
        logBtn.disabled = true;
        logStatus.replaceChildren();
        try {
          const isPurchase = logTypeSel.value === 'purchase';
          const rev = isPurchase ? Number(logRevInp.value) : 0;
          if (!Number.isFinite(rev) || rev < 0) {
            throw new Error('Revenue must be a finite non-negative number.');
          }
          const logged = await apiClient.logExperimentEvent({
            experiment_name: logExpSel.value,
            customer_id: logCidInp.value.trim(),
            event_type: logTypeSel.value,
            is_synthetic: true,
            session_id: logSessInp.value.trim() || null,
            stock_code: logStockInp.value.trim() || null,
            revenue: rev,
          });
          if (!logStatus.isConnected) return;
          showToast(`Logged ${logged.event_type} for ${logged.customer_id} (${logged.variant}).`);
          loadAll();
        } catch (err) {
          if (!logStatus.isConnected) return;
          logStatus.replaceChildren(
            renderErrorState('Event Logging Rejected', err?.message || 'Could not log event.')
          );
        } finally {
          logBtn.disabled = false;
        }
      });

      loadResults();
    }

    createForm.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      if (createBtn.disabled) return;
      createBtn.disabled = true;
      createStatus.replaceChildren();
      try {
        const created = await apiClient.createExperiment({
          experiment_name: expNameInp.value.trim(),
          description: expDescInp.value.trim(),
          variants: [ctrlInp.value.trim(), treatInp.value.trim()],
        });
        if (!createStatus.isConnected) return;
        selectedInspectExp = created.experiment_name;
        showToast(`Experiment "${created.experiment_name}" created.`);
        loadAll();
      } catch (err) {
        if (!createStatus.isConnected) return;
        createStatus.replaceChildren(
          renderErrorState('Could Not Create Experiment', err?.message || 'Creation failed.')
        );
      } finally {
        createBtn.disabled = false;
      }
    });
  }

  loadAll();
  return root;
}

function renderExperimentResults(container, res) {
  const variantsTable = Array.isArray(res.variants_table) ? res.variants_table : [];
  const totalImpressions = variantsTable.reduce((acc, r) => acc + (Number(r.impressions) || 0), 0);

  if (variantsTable.length === 0 || totalImpressions === 0) {
    container.replaceChildren(
      renderEmptyState(
        'No Logged Impressions in Selected Scope',
        `No A/B impression events found for "${res.experiment_name}" under the selected telemetry filter.`
      )
    );
    return;
  }

  const frag = document.createDocumentFragment();
  const comparison = res.comparison || {};
  const warnings = Array.isArray(comparison.warnings) ? comparison.warnings : [];
  if (warnings.length > 0) {
    const warnWrap = el('div', { className: 'nx-ab-warnings' });
    for (const w of warnings) {
      warnWrap.appendChild(renderInfoBanner('Sample / Statistical Caution', String(w), 'var(--nx-warning)'));
    }
    frag.appendChild(warnWrap);
  }

  // Statistical Comparison KPIs
  if (comparison && comparison.control_variant) {
    frag.appendChild(
      renderSectionHead(
        'Statistical Significance Summary',
        'Two-proportion comparison against exposed customers (requires >= 30 per variant; synthetic data does not prove causal lift).'
      )
    );
    const stat = comparison.statistical_test || {};
    const pVal = stat.p_value;
    const relUplift = comparison.relative_uplift;
    const ciLow = stat.ci_95_low;
    const ciHigh = stat.ci_95_high;
    const isSig =
      pVal !== null &&
      pVal !== undefined &&
      Number.isFinite(Number(pVal)) &&
      Number(pVal) < 0.05 &&
      !comparison.sample_size_warning;

    const upliftStr =
      relUplift !== null && relUplift !== undefined && Number.isFinite(Number(relUplift))
        ? `${Number(relUplift) >= 0 ? '+' : ''}${(Number(relUplift) * 100).toFixed(2)}%`
        : 'N/A (0% ctrl)';
    const pStr =
      pVal !== null && pVal !== undefined && Number.isFinite(Number(pVal))
        ? Number(pVal).toFixed(4)
        : 'N/A';
    const ciStr =
      ciLow !== null &&
      ciLow !== undefined &&
      ciHigh !== null &&
      ciHigh !== undefined &&
      Number.isFinite(Number(ciLow)) &&
      Number.isFinite(Number(ciHigh))
        ? `95% CI: [${Number(ciLow).toFixed(3)}, ${Number(ciHigh).toFixed(3)}]`
        : 'Insufficient data';

    const kpiGrid = el('div', { className: 'nx-kpi-grid', attrs: { style: 'margin-top: 16px;' } });
    kpiGrid.append(
      renderKpiCard({
        label: 'Control Conv. Rate',
        value: formatPct(comparison.control_conversion_rate),
        helpText: `Exposed: ${intFmt.format(comparison.control_exposed ?? 0)}`,
        accentColor: 'var(--nx-primary)',
      }),
      renderKpiCard({
        label: 'Treatment Conv. Rate',
        value: formatPct(comparison.treatment_conversion_rate),
        helpText: `Exposed: ${intFmt.format(comparison.treatment_exposed ?? 0)}`,
        accentColor: 'var(--nx-info)',
      }),
      renderKpiCard({
        label: 'Relative Uplift',
        value: upliftStr,
        helpText: `Abs. diff: ${formatPct(comparison.absolute_conversion_diff)}`,
        accentColor: 'var(--nx-success)',
      }),
      renderKpiCard({
        label: `p-value (${stat.test_used || 'N/A'})`,
        value: pStr,
        helpText: `${isSig ? 'Significant (p < 0.05)' : 'Not significant / underpowered'} · ${ciStr}`,
        accentColor: 'var(--nx-warning)',
      })
    );
    frag.appendChild(kpiGrid);
  }

  // Variant Table
  const tableWrap = el('div', { attrs: { style: 'margin-top: 16px; margin-bottom: 16px;' } });
  tableWrap.appendChild(
    renderTable({
      columns: [
        { key: 'variant', label: 'Variant' },
        { key: 'exposed_customers', label: 'Exposed', numeric: true, format: (v) => intFmt.format(v ?? 0) },
        { key: 'impressions', label: 'Impressions', numeric: true, format: (v) => intFmt.format(v ?? 0) },
        { key: 'clicks', label: 'Clicks', numeric: true, format: (v) => intFmt.format(v ?? 0) },
        { key: 'ctr', label: 'CTR', numeric: true, format: formatPct },
        { key: 'add_to_cart_rate', label: 'Add-to-Cart Rate', numeric: true, format: formatPct },
        { key: 'purchase_conversion_rate', label: 'Purchase Conv. Rate', numeric: true, format: formatPct },
        { key: 'total_revenue', label: 'Total Demo Rev (£)', numeric: true, format: formatGBP },
        { key: 'revenue_per_exposed_customer', label: 'Rev / Exposed (£)', numeric: true, format: formatGBP },
      ],
      rows: variantsTable,
    })
  );
  frag.appendChild(tableWrap);

  // Charts
  const chartsGrid = el('div', { className: 'nx-grid-2' });
  const funnelCard = el('section', {
    className: 'nx-chart-card',
    children: [
      el('div', {
        className: 'nx-chart-head',
        children: [el('div', { className: 'nx-chart-title', text: 'Conversion Funnel (Unique Customers)' })],
      }),
    ],
  });
  const funnelCanvas = el('div', { className: 'nx-chart-canvas' });
  funnelCard.appendChild(funnelCanvas);

  const ratesCard = el('section', {
    className: 'nx-chart-card',
    children: [
      el('div', {
        className: 'nx-chart-head',
        children: [el('div', { className: 'nx-chart-title', text: 'Funnel Rates Comparison' })],
      }),
    ],
  });
  const ratesCanvas = el('div', { className: 'nx-chart-canvas' });
  ratesCard.appendChild(ratesCanvas);

  chartsGrid.append(funnelCard, ratesCard);
  frag.appendChild(chartsGrid);
  container.replaceChildren(frag);

  // Plot Funnel
  const funnelRows = Array.isArray(res.funnel) ? res.funnel : [];
  const variantNames = variantsTable.map((v) => v.variant);
  renderPlotlyChart(
    funnelCanvas,
    (theme) =>
      variantNames.map((vName, idx) => {
        const rows = funnelRows.filter((r) => r.variant === vName);
        return {
          name: vName,
          x: rows.map((r) => r.stage),
          y: rows.map((r) => r.unique_customers),
          type: 'bar',
          marker: { color: theme.palette[idx % theme.palette.length] },
        };
      }),
    {
      barmode: 'group',
      bargap: 0.26,
      margin: { l: 56, r: 20, t: 24, b: 86 },
      xaxis: { tickangle: -18, automargin: true },
      yaxis: { title: 'Unique Customers', rangemode: 'nonnegative', automargin: true },
    }
  );

  // Plot Rates
  const hasNonZeroRate = variantsTable.some(
    (r) =>
      Number(r.ctr) > 0 ||
      Number(r.add_to_cart_rate) > 0 ||
      Number(r.purchase_conversion_rate) > 0
  );
  renderPlotlyChart(
    ratesCanvas,
    (theme) =>
      variantsTable.map((row, idx) => ({
        name: row.variant,
        x: ['CTR', 'Add-to-Cart Rate', 'Purchase Conv. Rate'],
        y: [row.ctr, row.add_to_cart_rate, row.purchase_conversion_rate],
        type: 'bar',
        marker: { color: theme.palette[idx % theme.palette.length] },
      })),
    {
      barmode: 'group',
      bargap: 0.26,
      margin: { l: 60, r: 20, t: 24, b: 56 },
      xaxis: { automargin: true },
      yaxis: hasNonZeroRate
        ? { title: 'Rate', tickformat: '.1%', rangemode: 'nonnegative', automargin: true }
        : { title: 'Rate', tickformat: '.1%', range: [0, 0.1], automargin: true },
    }
  );
}
