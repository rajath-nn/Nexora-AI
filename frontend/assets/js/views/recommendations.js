/**
 * Personalized Recommendations view powered by /api/recommendations/*.
 */

import { apiClient } from '../api.js';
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
  showToast,
} from '../components.js';
import { getRecSessionId } from '../state.js';

const intFmt = new Intl.NumberFormat('en-US');
const gbpFmt = new Intl.NumberFormat('en-GB', {
  style: 'currency',
  currency: 'GBP',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function formatCurrency(val) {
  const num = Number(val);
  return Number.isFinite(num) ? gbpFmt.format(num) : 'N/A';
}

function resolveStatusTone(status) {
  if (status === 'existing_rich') return 'success';
  if (status === 'existing_limited') return 'info';
  return 'warning';
}

export function renderRecommendationsView() {
  const root = el('div');

  root.appendChild(
    renderPageHeader({
      title: 'Product Recommendations',
      subtitle: 'Personalized product discovery based on historical purchase behavior.',
      badgeText: 'Live Model Inference',
      badgeTone: 'primary',
    })
  );

  const shell = el('div');
  root.appendChild(shell);

  let state = {
    mode: 'catalog',
    customers: [],
    seedProducts: [],
    models: [],
    selectedCustomer: '',
    customCustomer: 'NEW_CUST_001',
    selectedModel: 'Hybrid',
    seedStockCode: '',
    topN: 10,
    logImpressions: false,
    isSubmitting: false,
  };

  async function initOptions() {
    shell.replaceChildren(renderLoadingSkeletons(3, 120));
    try {
      const opts = await apiClient.getRecommendationOptions(500);
      if (!shell.isConnected) return;

      state.customers = Array.isArray(opts.customers) ? opts.customers : [];
      state.seedProducts = Array.isArray(opts.seed_products) ? opts.seed_products : [];
      state.models = Array.isArray(opts.models) ? opts.models : ['Hybrid'];
      state.selectedCustomer = state.customers[0] || '';
      state.selectedModel = state.models[0] || 'Hybrid';

      renderWorkspace();
    } catch (err) {
      if (!shell.isConnected) return;
      shell.replaceChildren(
        renderErrorState(
          'Failed to Load Recommendation Options',
          err?.message || 'Could not retrieve customer catalog and model list.',
          initOptions
        )
      );
    }
  }

  function renderWorkspace() {
    shell.replaceChildren();

    const controlsCard = el('section', {
      className: 'nx-rec-toolbar-card',
      attrs: { 'aria-label': 'Recommendation configuration' },
    });
    const controlsGrid = el('div', { className: 'nx-rec-controls' });

    // Group 1: Customer Selection
    const customerGroup = el('div', { className: 'nx-rec-group' });
    customerGroup.appendChild(el('div', { className: 'nx-rec-group-title', text: 'Customer' }));

    const modeGroup = el('div', {
      className: 'nx-rec-mode-tabs',
      attrs: { role: 'group', 'aria-label': 'Customer Input Mode' },
    });
    const btnCatalog = el('button', {
      className: `nx-mode-btn ${state.mode === 'catalog' ? 'is-active' : ''}`,
      text: 'Catalog Customer',
      attrs: {
        type: 'button',
        'aria-pressed': state.mode === 'catalog' ? 'true' : 'false',
      },
    });
    const btnCustom = el('button', {
      className: `nx-mode-btn ${state.mode === 'custom' ? 'is-active' : ''}`,
      text: 'Custom / New ID',
      attrs: {
        type: 'button',
        'aria-pressed': state.mode === 'custom' ? 'true' : 'false',
      },
    });
    modeGroup.append(btnCatalog, btnCustom);
    customerGroup.appendChild(modeGroup);

    const customerSlot = el('div', { className: 'nx-rec-customer-inputs' });
    customerGroup.appendChild(customerSlot);

    // Group 2: Recommendation Configuration
    const configGroup = el('div', { className: 'nx-rec-group' });
    configGroup.appendChild(
      el('div', { className: 'nx-rec-group-title', text: 'Recommendation Configuration' })
    );

    const configGrid = el('div', { className: 'nx-rec-config-grid' });

    const modelSelect = el('select', {
      className: 'nx-select',
      attrs: { id: 'nx-rec-model' },
    });
    for (const m of state.models) {
      const opt = el('option', { text: m, attrs: { value: m } });
      if (m === state.selectedModel) opt.selected = true;
      modelSelect.appendChild(opt);
    }
    modelSelect.addEventListener('change', () => {
      state.selectedModel = modelSelect.value;
    });

    const seedSelect = el('select', {
      className: 'nx-select',
      attrs: { id: 'nx-rec-seed' },
    });
    seedSelect.appendChild(el('option', { text: 'None', attrs: { value: '' } }));
    for (const item of state.seedProducts) {
      const label = `${item.stock_code} — ${item.description || 'UNKNOWN PRODUCT'}`;
      seedSelect.appendChild(el('option', { text: label, attrs: { value: item.stock_code } }));
    }
    seedSelect.addEventListener('change', () => {
      state.seedStockCode = seedSelect.value;
    });

    const topNSelect = el('select', {
      className: 'nx-select',
      attrs: { id: 'nx-rec-topn' },
    });
    for (const n of [5, 10, 15, 20]) {
      const opt = el('option', { text: `${n} suggestions`, attrs: { value: String(n) } });
      if (n === state.topN) opt.selected = true;
      topNSelect.appendChild(opt);
    }
    topNSelect.addEventListener('change', () => {
      state.topN = Number(topNSelect.value) || 10;
    });

    configGrid.append(
      el('div', {
        className: 'nx-field',
        children: [
          el('label', { className: 'nx-label', text: 'Model', attrs: { for: 'nx-rec-model' } }),
          modelSelect,
        ],
      }),
      el('div', {
        className: 'nx-field',
        children: [
          el('label', {
            className: 'nx-label',
            text: 'Seed Product',
            attrs: { for: 'nx-rec-seed' },
          }),
          seedSelect,
        ],
      }),
      el('div', {
        className: 'nx-field',
        children: [
          el('label', { className: 'nx-label', text: 'Top-N', attrs: { for: 'nx-rec-topn' } }),
          topNSelect,
        ],
      })
    );
    configGroup.appendChild(configGrid);

    // Group 3: Demo Tracking & Primary Action
    const actionCol = el('div', { className: 'nx-rec-actions-col' });
    const logCheck = el('input', {
      attrs: { type: 'checkbox', id: 'nx-rec-log' },
    });
    logCheck.checked = state.logImpressions;
    logCheck.addEventListener('change', () => {
      state.logImpressions = logCheck.checked;
    });
    actionCol.appendChild(
      el('label', {
        className: 'nx-checkbox-row',
        attrs: { for: 'nx-rec-log' },
        children: [logCheck, el('span', { text: 'Log UI demo impressions' })],
      })
    );

    const submitBtn = el('button', {
      className: 'nx-btn nx-btn-primary',
      text: 'Generate Recommendations',
      attrs: { type: 'button', id: 'nx-rec-submit' },
    });
    actionCol.appendChild(submitBtn);

    controlsGrid.append(customerGroup, configGroup, actionCol);
    controlsCard.appendChild(controlsGrid);
    shell.appendChild(controlsCard);

    const profileSection = el('section', {
      className: 'nx-rec-profile-section',
      attrs: { 'aria-label': 'Customer profile', 'aria-live': 'polite' },
    });
    const resultsSection = el('section', {
      className: 'nx-rec-results-section',
      attrs: { 'aria-label': 'Recommendation results', 'aria-live': 'polite' },
    });
    let profileRequestSeq = 0;
    let recRequestSeq = 0;

    resultsSection.appendChild(
      renderEmptyState(
        'Ready to Generate Recommendations',
        'Select a customer, ranking model, and top-N limit above, then click Generate Recommendations.'
      )
    );
    shell.append(profileSection, resultsSection);

    function activeCustomerId() {
      return (state.mode === 'catalog' ? state.selectedCustomer : state.customCustomer).trim();
    }

    function renderCustomerInputs() {
      customerSlot.replaceChildren();
      if (state.mode === 'catalog') {
        customerSlot.classList.remove('is-single');
        const filterInput = el('input', {
          className: 'nx-input',
          attrs: {
            type: 'search',
            id: 'nx-rec-filter',
            placeholder: 'Filter IDs…',
            'aria-label': 'Filter customer IDs',
          },
        });
        const custSelect = el('select', {
          className: 'nx-select',
          attrs: { id: 'nx-rec-customer' },
        });

        const populateCustomers = (query = '') => {
          const q = query.trim().toLowerCase();
          const filtered = q
            ? state.customers.filter((c) => c.toLowerCase().includes(q))
            : state.customers;
          custSelect.replaceChildren();
          if (filtered.length === 0) {
            custSelect.appendChild(
              el('option', { text: 'No matching customers', attrs: { value: '' } })
            );
            state.selectedCustomer = '';
            return;
          }
          for (const cid of filtered) {
            const opt = el('option', { text: cid, attrs: { value: cid } });
            if (cid === state.selectedCustomer) opt.selected = true;
            custSelect.appendChild(opt);
          }
          if (!filtered.includes(state.selectedCustomer)) {
            state.selectedCustomer = filtered[0];
            custSelect.value = state.selectedCustomer;
          }
        };

        populateCustomers();
        filterInput.addEventListener('input', () => {
          populateCustomers(filterInput.value);
          loadProfile();
        });
        custSelect.addEventListener('change', () => {
          state.selectedCustomer = custSelect.value;
          loadProfile();
        });

        customerSlot.append(
          el('div', {
            className: 'nx-field',
            children: [
              el('label', {
                className: 'nx-label',
                text: 'Search Catalog',
                attrs: { for: 'nx-rec-filter' },
              }),
              filterInput,
            ],
          }),
          el('div', {
            className: 'nx-field',
            children: [
              el('label', {
                className: 'nx-label',
                text: 'Customer ID',
                attrs: { for: 'nx-rec-customer' },
              }),
              custSelect,
            ],
          })
        );
      } else {
        customerSlot.classList.add('is-single');
        const customInput = el('input', {
          className: 'nx-input',
          attrs: {
            type: 'text',
            id: 'nx-rec-custom-id',
            value: state.customCustomer,
            placeholder: 'e.g., NEW_CUST_001',
          },
        });
        customInput.addEventListener('input', () => {
          state.customCustomer = customInput.value;
        });
        customInput.addEventListener('blur', loadProfile);
        customerSlot.appendChild(
          el('div', {
            className: 'nx-field',
            children: [
              el('label', {
                className: 'nx-label',
                text: 'Custom / New Customer ID',
                attrs: { for: 'nx-rec-custom-id' },
              }),
              customInput,
            ],
          })
        );
      }
    }

    async function loadProfile() {
      const reqId = ++profileRequestSeq;
      const cid = activeCustomerId();
      if (!cid) {
        profileSection.replaceChildren(
          renderEmptyState(
            'Customer ID Required',
            'Enter or select a valid Customer ID to inspect profile history.'
          )
        );
        return;
      }

      profileSection.replaceChildren(
        renderSectionHead('Customer Profile'),
        renderLoadingSkeletons(1, 96)
      );

      try {
        const profile = await apiClient.getCustomerProfile(cid);
        if (reqId !== profileRequestSeq || !profileSection.isConnected) return;

        const frag = document.createDocumentFragment();
        const cat = profile.catalog_summary || {};
        const orders =
          cat.purchase_count !== undefined && cat.purchase_count !== null
            ? intFmt.format(Number(cat.purchase_count))
            : '0 (N/A)';
        const trainProducts = intFmt.format(Number(profile.train_history_count ?? 0));
        const spend =
          cat.total_spend !== undefined && cat.total_spend !== null
            ? formatCurrency(cat.total_spend)
            : 'N/A';
        const country = cat.country ? String(cat.country) : 'Unknown';

        frag.appendChild(
          el('div', {
            className: 'nx-rec-profile-header',
            children: [
              el('div', {
                className: 'nx-rec-profile-identity',
                children: [
                  el('h2', {
                    className: 'nx-rec-profile-title',
                    text: `Customer ${profile.customer_id}`,
                  }),
                  renderBadge(
                    profile.status_label || 'Unknown',
                    resolveStatusTone(profile.status)
                  ),
                ],
              }),
            ],
          })
        );

        frag.appendChild(
          renderStatStrip([
            {
              label: 'Historical Orders',
              value: orders,
              caption: 'Completed catalog invoices',
            },
            {
              label: 'Training Products',
              value: trainProducts,
              caption: 'Distinct items in train split',
            },
            {
              label: 'Historical Spend',
              value: spend,
              caption: 'Cumulative UCI spend',
            },
            {
              label: 'Primary Market',
              value: country,
              caption: 'Customer catalog country',
            },
          ])
        );

        const recent = Array.isArray(profile.recent_purchases) ? profile.recent_purchases : [];
        if (recent.length > 0) {
          const details = el('details', { className: 'nx-details' });
          details.appendChild(
            el('summary', {
              text: `Historical Purchases for Customer ${profile.customer_id} (${recent.length} shown)`,
            })
          );
          details.appendChild(
            renderTable({
              columns: [
                {
                  key: 'image_url',
                  label: 'Image',
                  cellClass: 'nx-thumb-cell',
                  render: (_v, row) => renderProductThumbnail(row, { variant: 'thumb' }),
                },
                { key: 'StockCode', label: 'StockCode', mono: true },
                { key: 'Description', label: 'Description' },
                {
                  key: 'purchase_frequency',
                  label: 'Orders',
                  numeric: true,
                  format: (v) => intFmt.format(Number(v) || 0),
                },
                {
                  key: 'total_quantity',
                  label: 'Quantity',
                  numeric: true,
                  format: (v) => intFmt.format(Number(v) || 0),
                },
                {
                  key: 'total_spend',
                  label: 'Total Spend (£)',
                  numeric: true,
                  format: formatCurrency,
                },
              ],
              rows: recent,
            })
          );
          frag.appendChild(details);
        }

        profileSection.replaceChildren(frag);
      } catch (err) {
        if (reqId !== profileRequestSeq || !profileSection.isConnected) return;
        profileSection.replaceChildren(
          renderErrorState(
            'Failed to Load Customer Profile',
            err?.message || 'Unable to inspect customer profile.',
            loadProfile
          )
        );
      }
    }

    async function handleGenerate() {
      const reqId = ++recRequestSeq;
      const cid = activeCustomerId();
      if (!cid) {
        resultsSection.replaceChildren(
          renderErrorState('Invalid Input', 'Please select or enter a non-empty Customer ID.')
        );
        return;
      }

      state.isSubmitting = true;
      submitBtn.disabled = true;
      submitBtn.textContent = 'Generating…';
      resultsSection.replaceChildren(
        renderSectionHead('Generating Recommendations'),
        renderLoadingSkeletons(3, 180)
      );

      try {
        const payload = {
          customer_id: cid,
          model_name: state.selectedModel,
          top_n: state.topN,
          seed_stock_code: state.seedStockCode || null,
          log_impressions: state.logImpressions,
          session_id: state.logImpressions ? getRecSessionId() : null,
        };
        const res = await apiClient.generateRecommendations(payload);
        if (reqId !== recRequestSeq || !resultsSection.isConnected) return;

        if (
          state.logImpressions &&
          Array.isArray(res.recommendations) &&
          res.recommendations.length > 0
        ) {
          if (res.logged_impressions > 0) {
            showToast(`Logged ${res.logged_impressions} UI demo impressions (is_synthetic=True).`);
          } else {
            showToast('Impressions already logged for this session.');
          }
        }

        renderRecommendationResults(resultsSection, res);
      } catch (err) {
        if (reqId !== recRequestSeq || !resultsSection.isConnected) return;
        resultsSection.replaceChildren(
          renderErrorState(
            'Recommendation Generation Failed',
            err?.message || 'Request failed.',
            handleGenerate
          )
        );
      } finally {
        if (reqId === recRequestSeq) {
          state.isSubmitting = false;
          submitBtn.disabled = false;
          submitBtn.textContent = 'Generate Recommendations';
        }
      }
    }

    btnCatalog.addEventListener('click', () => {
      if (state.mode === 'catalog') return;
      state.mode = 'catalog';
      btnCatalog.classList.add('is-active');
      btnCustom.classList.remove('is-active');
      btnCatalog.setAttribute('aria-pressed', 'true');
      btnCustom.setAttribute('aria-pressed', 'false');
      renderCustomerInputs();
      loadProfile();
    });

    btnCustom.addEventListener('click', () => {
      if (state.mode === 'custom') return;
      state.mode = 'custom';
      btnCustom.classList.add('is-active');
      btnCatalog.classList.remove('is-active');
      btnCustom.setAttribute('aria-pressed', 'true');
      btnCatalog.setAttribute('aria-pressed', 'false');
      renderCustomerInputs();
      loadProfile();
    });

    submitBtn.addEventListener('click', handleGenerate);

    renderCustomerInputs();
    loadProfile();
  }

  initOptions();
  return root;
}

function renderRecommendationResults(container, res) {
  const recs = Array.isArray(res.recommendations) ? res.recommendations : [];
  if (recs.length === 0) {
    container.replaceChildren(
      renderEmptyState(
        'No Recommendations Available',
        'The selected model could not produce recommendations for this customer.'
      )
    );
    return;
  }

  const frag = document.createDocumentFragment();
  frag.appendChild(
    renderSectionHead(
      `Top ${recs.length} Model-Generated Suggestions (${res.model_used})`,
      'Suggestions are derived from historical UCI purchase patterns; displayed prices reflect historical catalog averages rather than live inventory.'
    )
  );

  if (res.is_fallback) {
    frag.appendChild(
      renderInfoBanner(
        'Cold-Start / Non-Personalized Fallback Active',
        String(recs[0].recommendation_reason || 'Popularity/content fallback applied.'),
        'var(--nx-warning)'
      )
    );
  } else {
    frag.appendChild(
      renderInfoBanner(
        'Personalized Ranking Active',
        `Excluded ${intFmt.format(res.excluded_purchased_count || 0)} previously purchased training items for customer ${res.customer_id}.`,
        'var(--nx-success)'
      )
    );
  }

  // Featured Top 3 Cards
  const featuredRecs = recs.slice(0, 3);
  const featuredGrid = el('div', { className: 'nx-rec-featured' });

  for (const item of featuredRecs) {
    const media = renderProductThumbnail(item, { variant: 'card', showMatchBadge: true });
    media.classList.add('nx-product-media-stage');

    const hasScore =
      item.recommendation_score !== undefined && item.recommendation_score !== null;
    const hasPrice = item.avg_unit_price !== undefined && item.avg_unit_price !== null;

    const metricCells = [];
    if (hasScore) {
      metricCells.push(
        el('div', {
          children: [
            el('div', { className: 'nx-product-metric-label', text: 'Model Score' }),
            el('div', {
              className: 'nx-product-metric-val',
              text: Number(item.recommendation_score).toFixed(4),
            }),
          ],
        })
      );
    }
    if (hasPrice) {
      metricCells.push(
        el('div', {
          children: [
            el('div', { className: 'nx-product-metric-label', text: 'Avg. Historical Price' }),
            el('div', {
              className: 'nx-product-metric-val',
              text: formatCurrency(item.avg_unit_price),
            }),
          ],
        })
      );
    }

    featuredGrid.appendChild(
      el('article', {
        className: 'nx-product-card',
        children: [
          media,
          el('div', {
            className: 'nx-product-card-top',
            children: [
              renderBadge(`Rank #${item.rank ?? '-'}`, 'neutral'),
              el('code', { className: 'nx-mono', text: item.StockCode || '' }),
            ],
          }),
          el('h3', {
            className: 'nx-product-title',
            text: item.Description || 'UNKNOWN PRODUCT',
          }),
          el('div', {
            className: 'nx-product-reason',
            text: item.recommendation_reason || res.model_used,
          }),
          metricCells.length > 0
            ? el('div', { className: 'nx-product-metrics', children: metricCells })
            : null,
        ],
      })
    );
  }
  frag.appendChild(featuredGrid);

  // Remaining Ranked Recommendations (starts at rank 4 — no duplication of top 3)
  const remainingRecs = recs.slice(3);
  const remainingHead = renderSectionHead(
    remainingRecs.length > 0
      ? `Remaining Ranked Recommendations (Ranks 4–${recs.length})`
      : 'Remaining Ranked Recommendations',
    'Additional ranked products following the top three featured suggestions.'
  );
  remainingHead.classList.add('nx-rec-remaining-head');
  frag.appendChild(remainingHead);

  if (remainingRecs.length === 0) {
    frag.appendChild(
      renderEmptyState(
        'No Additional Recommendations',
        'All generated suggestions are shown in the featured cards above.'
      )
    );
  } else {
    const columns = [
      { key: 'rank', label: 'Rank', numeric: true },
      {
        key: 'image_url',
        label: 'Image',
        cellClass: 'nx-thumb-cell',
        render: (_v, row) => renderProductThumbnail(row, { variant: 'thumb' }),
      },
      { key: 'StockCode', label: 'StockCode', mono: true },
      { key: 'Description', label: 'Description' },
    ];
    if (remainingRecs.some((r) => r.recommendation_score !== undefined)) {
      columns.push({
        key: 'recommendation_score',
        label: 'Model Score',
        numeric: true,
        format: (v) => (v !== undefined && v !== null ? Number(v).toFixed(4) : '—'),
      });
    }
    if (remainingRecs.some((r) => r.avg_unit_price !== undefined)) {
      columns.push({
        key: 'avg_unit_price',
        label: 'Avg. Historical Price (£)',
        numeric: true,
        format: formatCurrency,
      });
    }
    if (remainingRecs.some((r) => r.total_quantity_sold !== undefined)) {
      columns.push({
        key: 'total_quantity_sold',
        label: 'Historical Qty Sold',
        numeric: true,
        format: (v) => (v !== undefined && v !== null ? intFmt.format(Number(v)) : '—'),
      });
    }
    if (remainingRecs.some((r) => r.order_count !== undefined)) {
      columns.push({
        key: 'order_count',
        label: 'Historical Orders',
        numeric: true,
        format: (v) => (v !== undefined && v !== null ? intFmt.format(Number(v)) : '—'),
      });
    }
    columns.push({ key: 'recommendation_reason', label: 'Reason / Strategy' });

    frag.appendChild(renderTable({ columns, rows: remainingRecs }));
  }

  container.replaceChildren(frag);
}
