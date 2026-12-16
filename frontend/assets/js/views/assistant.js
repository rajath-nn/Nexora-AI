/**
 * AI Shopping Assistant view powered by POST /api/assistant/chat.
 */

import { apiClient } from '../api.js';
import {
  el,
  renderBadge,
  renderErrorState,
  renderLoadingSkeletons,
  renderPageHeader,
  renderProductThumbnail,
} from '../components.js';
import { appState } from '../state.js';

const DEFAULT_EXAMPLES = [
  'white metal lantern',
  'most sold products',
  'red retrospot jumbo bag',
  'regency cakestand',
];

const ASSISTANT_DISCLOSURE =
  'Grounded in the historical UCI Online Retail catalog (Dec 2010–Dec 2011). Not connected to live retail inventory; prices reflect historical catalog averages rather than verified live pricing or stock.';

function nowTimeLabel() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatPrice(val) {
  const num = Number(val);
  return Number.isFinite(num) ? `£${num.toFixed(2)}` : 'N/A';
}

function formatScore(val) {
  const num = Number(val);
  return Number.isFinite(num) ? num.toFixed(4) : '—';
}

function buildProductRow(item, { scoreKey, scoreLabel, reasonKey = null }) {
  const subParts = [
    el('code', { className: 'nx-mono', text: item.StockCode || '' }),
  ];
  if (reasonKey && item[reasonKey]) {
    subParts.push(el('span', { text: String(item[reasonKey]) }));
  }

  const metrics = [
    el('div', {
      children: [
        el('div', { className: 'nx-ast-metric-label', text: 'Avg. Hist. Price' }),
        el('div', { className: 'nx-ast-metric-val', text: formatPrice(item.avg_unit_price) }),
      ],
    }),
    el('div', {
      children: [
        el('div', { className: 'nx-ast-metric-label', text: scoreLabel }),
        el('div', { className: 'nx-ast-metric-val', text: formatScore(item[scoreKey]) }),
      ],
    }),
  ];

  return el('div', {
    className: 'nx-ast-product-row',
    children: [
      renderProductThumbnail(item, { variant: 'thumb' }),
      el('div', {
        className: 'nx-ast-product-info',
        children: [
          el('div', {
            className: 'nx-ast-product-title',
            text: item.Description || 'UNKNOWN PRODUCT',
          }),
          el('div', { className: 'nx-ast-product-sub', children: subParts }),
        ],
      }),
      el('div', { className: 'nx-ast-product-metrics', children: metrics }),
    ],
  });
}

export function renderAssistantView() {
  const root = el('div');

  root.appendChild(
    renderPageHeader({
      title: 'AI Shopping Assistant',
      subtitle:
        'Explore the historical product catalog through natural-language search and personalized recommendations.',
      badgeText: 'Catalog-Grounded · Local Inference',
      badgeTone: 'primary',
    })
  );

  if (!Array.isArray(appState.assistantMessages)) {
    appState.assistantMessages = [];
  }

  let customers = [];
  let custMode = 'guest';
  let selectedCustomer = '';
  let customCustomer = 'NEW_CUST_001';
  let topK = 5;
  let useSemantic = false;
  let enableLlm = false;
  let isSending = false;
  let chatGeneration = 0;

  const workspace = el('div', { className: 'nx-ast-workspace' });

  // Left Column: Settings Rail (collapsible on tablet/mobile)
  const rail = el('aside', {
    className: 'nx-ast-rail',
    attrs: { 'aria-label': 'Assistant settings' },
  });
  const isDesktop =
    typeof window !== 'undefined' ? window.innerWidth > 1024 : true;
  const settingsDetails = el('details', {
    className: 'nx-ast-settings-details',
    attrs: isDesktop ? { open: '' } : {},
  });
  settingsDetails.appendChild(
    el('summary', { className: 'nx-ast-settings-summary', text: 'Assistant Settings' })
  );

  const settingsBody = el('div', { className: 'nx-ast-settings-body' });

  // Group 1: Personalization
  const modeSelect = el('select', { className: 'nx-select', attrs: { id: 'nx-ast-mode' } });
  for (const [val, lbl] of [
    ['guest', 'Guest / Anonymous'],
    ['catalog', 'Select Catalog Customer'],
    ['custom', 'Enter Custom Customer ID'],
  ]) {
    modeSelect.appendChild(el('option', { text: lbl, attrs: { value: val } }));
  }
  const customerSlot = el('div', { className: 'nx-ast-rail-group' });
  const personalizationGroup = el('div', {
    className: 'nx-ast-rail-group',
    children: [
      el('div', { className: 'nx-ast-rail-label', text: 'Personalization' }),
      el('div', {
        className: 'nx-field',
        children: [
          el('label', {
            className: 'nx-label',
            text: 'Personalization Mode',
            attrs: { for: 'nx-ast-mode' },
          }),
          modeSelect,
        ],
      }),
      customerSlot,
    ],
  });

  // Group 2: Retrieval & Language Model
  const topKSelect = el('select', { className: 'nx-select', attrs: { id: 'nx-ast-topk' } });
  for (const k of [3, 5, 10]) {
    const opt = el('option', { text: `${k} products`, attrs: { value: String(k) } });
    if (k === topK) opt.selected = true;
    topKSelect.appendChild(opt);
  }

  const semCheck = el('input', { attrs: { type: 'checkbox', id: 'nx-ast-semantic' } });
  const llmCheck = el('input', { attrs: { type: 'checkbox', id: 'nx-ast-llm' } });

  const modelGroup = el('div', {
    className: 'nx-ast-rail-group',
    children: [
      el('div', { className: 'nx-ast-rail-label', text: 'Retrieval & Model' }),
      el('div', {
        className: 'nx-field',
        children: [
          el('label', {
            className: 'nx-label',
            text: 'Top-K Results',
            attrs: { for: 'nx-ast-topk' },
          }),
          topKSelect,
        ],
      }),
      el('label', {
        className: 'nx-checkbox-row',
        attrs: { for: 'nx-ast-semantic' },
        children: [semCheck, el('span', { text: 'Semantic Search' })],
      }),
      el('label', {
        className: 'nx-checkbox-row',
        attrs: { for: 'nx-ast-llm' },
        children: [llmCheck, el('span', { text: 'Local FLAN-T5' })],
      }),
    ],
  });

  // Group 3: Conversation Actions + Historical Disclosure
  const clearBtn = el('button', {
    className: 'nx-btn nx-btn-secondary',
    text: 'Clear Chat',
    attrs: { type: 'button', id: 'nx-ast-clear' },
  });
  const actionsGroup = el('div', {
    className: 'nx-ast-rail-group',
    children: [
      el('div', { className: 'nx-ast-rail-label', text: 'Conversation' }),
      clearBtn,
    ],
  });

  const disclosureNote = el('p', {
    className: 'nx-ast-disclosure-note',
    text: ASSISTANT_DISCLOSURE,
  });

  settingsBody.append(personalizationGroup, modelGroup, actionsGroup, disclosureNote);
  settingsDetails.appendChild(settingsBody);
  rail.appendChild(settingsDetails);

  // Right Column: Conversation Workspace
  const chatBox = el('section', {
    className: 'nx-chat-box',
    attrs: { 'aria-label': 'Assistant conversation' },
  });
  const chatHeader = el('div', { className: 'nx-chat-header' });
  const chatHeaderTitle = el('div', {
    className: 'nx-chat-header-title',
    text: 'Catalog Conversation',
  });
  const chatHeaderMeta = el('div', { className: 'nx-chat-header-meta' });
  chatHeader.append(chatHeaderTitle, chatHeaderMeta);

  const stream = el('div', {
    className: 'nx-chat-stream',
    attrs: { id: 'nx-ast-stream', role: 'log', 'aria-live': 'polite' },
  });

  const composerPrompts = el('div', { className: 'nx-ast-composer-prompts' });

  const form = el('form', { className: 'nx-chat-form' });
  const questionInput = el('input', {
    className: 'nx-input nx-chat-input',
    attrs: {
      type: 'text',
      id: 'nx-ast-input',
      placeholder: "Ask about products in the catalog (e.g., 'white metal lantern')…",
      maxlength: '1000',
      'aria-label': 'Product question',
    },
  });
  const sendBtn = el('button', {
    className: 'nx-btn nx-btn-primary',
    text: 'Send',
    attrs: { type: 'submit', id: 'nx-ast-send' },
  });
  form.append(questionInput, sendBtn);
  chatBox.append(chatHeader, stream, composerPrompts, form);

  workspace.append(rail, chatBox);
  root.appendChild(workspace);

  function activeCustomerId() {
    if (custMode === 'catalog') return selectedCustomer || null;
    if (custMode === 'custom') return customCustomer.trim() || null;
    return null;
  }

  function updateChatHeaderMeta() {
    const cid = activeCustomerId();
    const contextLabel = cid ? `Customer ${cid}` : 'Guest Mode';
    const retrievalLabel = useSemantic ? 'Semantic + TF-IDF' : 'TF-IDF';
    const llmLabel = enableLlm ? 'FLAN-T5 Requested' : 'Template Mode';

    chatHeaderMeta.replaceChildren(
      renderBadge(contextLabel, cid ? 'primary' : 'neutral'),
      renderBadge(retrievalLabel, 'neutral'),
      renderBadge(`Top-${topK}`, 'neutral'),
      renderBadge(llmLabel, 'neutral')
    );
  }

  function renderCustomerSlot() {
    customerSlot.replaceChildren();
    if (custMode === 'catalog') {
      const filterInp = el('input', {
        className: 'nx-input',
        attrs: {
          type: 'search',
          id: 'nx-ast-cust-filter',
          placeholder: 'Filter customer IDs…',
          'aria-label': 'Filter customer IDs',
        },
      });
      const sel = el('select', {
        className: 'nx-select',
        attrs: { id: 'nx-ast-customer', 'aria-label': 'Customer ID' },
      });

      const populate = (query = '') => {
        sel.replaceChildren();
        if (customers.length === 0) {
          sel.appendChild(el('option', { text: 'Loading customers…', attrs: { value: '' } }));
          return;
        }
        const q = query.trim().toLowerCase();
        const filtered = q
          ? customers.filter((c) => c.toLowerCase().includes(q))
          : customers;
        if (filtered.length === 0) {
          sel.appendChild(el('option', { text: 'No matching customers', attrs: { value: '' } }));
          selectedCustomer = '';
          updateChatHeaderMeta();
          return;
        }
        for (const cid of filtered) {
          const opt = el('option', { text: cid, attrs: { value: cid } });
          if (cid === selectedCustomer) opt.selected = true;
          sel.appendChild(opt);
        }
        if (!filtered.includes(selectedCustomer)) {
          selectedCustomer = filtered[0];
          sel.value = selectedCustomer;
        }
        updateChatHeaderMeta();
      };

      populate();
      filterInp.addEventListener('input', () => populate(filterInp.value));
      sel.addEventListener('change', () => {
        selectedCustomer = sel.value;
        updateChatHeaderMeta();
      });

      customerSlot.append(filterInp, sel);
    } else if (custMode === 'custom') {
      const inp = el('input', {
        className: 'nx-input',
        attrs: {
          type: 'text',
          id: 'nx-ast-custom-id',
          value: customCustomer,
          placeholder: 'e.g., NEW_CUST_001',
          'aria-label': 'Custom Customer ID',
        },
      });
      inp.addEventListener('input', () => {
        customCustomer = inp.value;
        updateChatHeaderMeta();
      });
      customerSlot.appendChild(inp);
    }
    updateChatHeaderMeta();
  }

  modeSelect.addEventListener('change', () => {
    custMode = modeSelect.value;
    renderCustomerSlot();
  });
  topKSelect.addEventListener('change', () => {
    topK = Number(topKSelect.value) || 5;
    updateChatHeaderMeta();
  });
  semCheck.addEventListener('change', () => {
    useSemantic = semCheck.checked;
    updateChatHeaderMeta();
  });
  llmCheck.addEventListener('change', () => {
    enableLlm = llmCheck.checked;
    updateChatHeaderMeta();
  });

  function createPromptChips(questions = DEFAULT_EXAMPLES) {
    const row = el('div', { className: 'nx-ast-prompts' });
    for (const q of questions) {
      const chip = el('button', {
        className: 'nx-prompt-chip',
        text: q,
        attrs: { type: 'button', 'aria-label': `Ask: ${q}` },
      });
      chip.addEventListener('click', () => submitQuestion(q));
      row.appendChild(chip);
    }
    return row;
  }

  function renderComposerPrompts() {
    composerPrompts.replaceChildren();
    if (appState.assistantMessages.length === 0) {
      composerPrompts.style.display = 'none';
      return;
    }
    composerPrompts.style.display = 'flex';
    composerPrompts.appendChild(
      el('span', { className: 'nx-ast-prompts-label', text: 'Try:' })
    );
    for (const q of DEFAULT_EXAMPLES) {
      const chip = el('button', {
        className: 'nx-prompt-chip',
        text: q,
        attrs: { type: 'button', 'aria-label': `Ask: ${q}` },
      });
      chip.addEventListener('click', () => submitQuestion(q));
      composerPrompts.appendChild(chip);
    }
  }

  function renderMessages() {
    stream.replaceChildren();
    renderComposerPrompts();

    if (appState.assistantMessages.length === 0) {
      stream.appendChild(
        el('div', {
          className: 'nx-ast-empty',
          children: [
            el('h2', {
              className: 'nx-ast-empty-title',
              text: 'What would you like to discover?',
            }),
            el('p', {
              className: 'nx-ast-empty-desc',
              text: 'Ask about products, historical purchases, or recommendations from the catalog.',
            }),
            createPromptChips(DEFAULT_EXAMPLES),
          ],
        })
      );
      return;
    }

    for (const msg of appState.assistantMessages) {
      if (msg.role === 'user') {
        stream.appendChild(
          el('div', {
            className: 'nx-msg nx-msg-user',
            children: [
              el('div', { className: 'nx-msg-meta', text: `You · ${msg.timestamp || ''}` }),
              el('div', { className: 'nx-bubble', text: msg.content }),
            ],
          })
        );
        continue;
      }

      if (msg.isError) {
        stream.appendChild(
          el('div', {
            className: 'nx-msg nx-msg-assistant',
            children: [
              el('div', {
                className: 'nx-msg-meta',
                text: `Assistant Error · ${msg.timestamp || ''}`,
              }),
              renderErrorState('Assistant Request Failed', msg.content),
            ],
          })
        );
        continue;
      }

      const retrieved = Array.isArray(msg.retrieved_products) ? msg.retrieved_products : [];
      const recommended = Array.isArray(msg.recommended_products)
        ? msg.recommended_products
        : [];

      const isLlmActuallyUsed = Boolean(msg.llm_used) && !msg.fallback_used;
      const metaChildren = [
        el('span', { text: `NEXORA Assistant · ${msg.timestamp || ''}` }),
        msg.response_source
          ? renderBadge(msg.response_source, isLlmActuallyUsed ? 'success' : 'neutral')
          : null,
        msg.retrieval_method
          ? renderBadge(`Retrieval: ${msg.retrieval_method}`, 'neutral')
          : null,
      ];
      if (retrieved.length > 0 || recommended.length > 0) {
        metaChildren.push(
          renderBadge(
            `${retrieved.length} retrieved · ${recommended.length} recommended`,
            'neutral'
          )
        );
      }

      const msgNode = el('div', {
        className: 'nx-msg nx-msg-assistant',
        children: [
          el('div', { className: 'nx-msg-meta', children: metaChildren }),
          el('div', { className: 'nx-bubble', text: msg.content }),
        ],
      });

      if (retrieved.length > 0) {
        const block = el('div', { className: 'nx-msg-block' });
        block.appendChild(
          el('div', {
            className: 'nx-msg-block-head',
            children: [
              el('span', { text: `Retrieved Catalog Products (${retrieved.length})` }),
              renderBadge('Direct Query Match', 'neutral'),
            ],
          })
        );
        block.appendChild(
          el('div', {
            className: 'nx-ast-product-list',
            children: retrieved.map((row) =>
              buildProductRow(row, {
                scoreKey: 'similarity_score',
                scoreLabel: 'Relevance',
              })
            ),
          })
        );
        msgNode.appendChild(block);
      }

      if (recommended.length > 0) {
        const recType = msg.recommendation_type || 'none';
        let recTitle = `Catalog Recommendations (${recommended.length})`;
        let recBadge = renderBadge('Catalog', 'neutral');
        if (recType === 'personalized') {
          recTitle = `Personalized Recommendations · Customer ${msg.customer_id} (${recommended.length})`;
          recBadge = renderBadge('Personalized', 'success');
        } else if (recType === 'cold_start_popularity') {
          recTitle = `Popularity Fallback Recommendations (${recommended.length})`;
          recBadge = renderBadge('Cold-Start Fallback', 'warning');
        } else if (recType === 'cold_start_content') {
          recTitle = `Content-Similarity Fallback Recommendations (${recommended.length})`;
          recBadge = renderBadge('Content Fallback', 'warning');
        }

        const recBlock = el('div', { className: 'nx-msg-block' });
        recBlock.appendChild(
          el('div', {
            className: 'nx-msg-block-head',
            children: [el('span', { text: recTitle }), recBadge],
          })
        );
        recBlock.appendChild(
          el('div', {
            className: 'nx-ast-product-list',
            children: recommended.map((row) =>
              buildProductRow(row, {
                scoreKey: 'recommendation_score',
                scoreLabel: 'Model Score',
                reasonKey: 'recommendation_reason',
              })
            ),
          })
        );
        msgNode.appendChild(recBlock);
      }

      stream.appendChild(msgNode);
    }

    stream.scrollTop = stream.scrollHeight;
  }

  async function submitQuestion(rawQuestion) {
    if (isSending) return;
    const cleanQuestion = String(rawQuestion || '').trim();
    if (!cleanQuestion) {
      stream.appendChild(
        renderErrorState('Question Required', 'Please enter a non-empty product question.')
      );
      stream.scrollTop = stream.scrollHeight;
      return;
    }

    isSending = true;
    const reqGeneration = chatGeneration;
    sendBtn.disabled = true;
    sendBtn.textContent = 'Searching…';
    questionInput.value = '';

    appState.assistantMessages.push({
      role: 'user',
      content: cleanQuestion,
      timestamp: nowTimeLabel(),
    });
    renderMessages();

    const typingNode = el('div', {
      className: 'nx-msg nx-msg-assistant',
      attrs: { role: 'status', 'aria-live': 'polite' },
      children: [
        el('div', { className: 'nx-msg-meta', text: 'NEXORA Assistant is searching catalog…' }),
        renderLoadingSkeletons(1, 68),
      ],
    });
    stream.appendChild(typingNode);
    stream.scrollTop = stream.scrollHeight;

    try {
      const reply = await apiClient.assistantChat({
        question: cleanQuestion,
        customer_id: activeCustomerId(),
        top_k: topK,
        use_semantic: useSemantic,
        enable_llm: enableLlm,
      });

      if (reqGeneration !== chatGeneration) return;

      if (!reply || !reply.answer) {
        throw new Error('Assistant returned an empty response.');
      }

      appState.assistantMessages.push({
        role: 'assistant',
        content: reply.answer,
        retrieved_products: reply.retrieved_products || [],
        recommended_products: reply.recommended_products || [],
        retrieval_method: reply.retrieval_method,
        llm_used: Boolean(reply.llm_used),
        fallback_used: Boolean(reply.fallback_used),
        response_source: reply.response_source,
        recommendation_type: reply.recommendation_type,
        customer_id: reply.customer_id,
        timestamp: nowTimeLabel(),
      });
    } catch (err) {
      if (reqGeneration !== chatGeneration) return;
      appState.assistantMessages.push({
        role: 'assistant',
        isError: true,
        content: err?.message || 'Unable to reach the shopping assistant API.',
        timestamp: nowTimeLabel(),
      });
    } finally {
      if (reqGeneration === chatGeneration) {
        isSending = false;
        sendBtn.disabled = false;
        sendBtn.textContent = 'Send';
        if (stream.isConnected) {
          renderMessages();
        }
      }
    }
  }

  form.addEventListener('submit', (evt) => {
    evt.preventDefault();
    submitQuestion(questionInput.value);
  });

  clearBtn.addEventListener('click', () => {
    chatGeneration += 1;
    appState.assistantMessages = [];
    isSending = false;
    sendBtn.disabled = false;
    sendBtn.textContent = 'Send';
    renderMessages();
  });

  updateChatHeaderMeta();
  renderMessages();

  // Load customer options silently for personalization dropdown
  apiClient
    .getRecommendationOptions(500)
    .then((opts) => {
      if (!root.isConnected) return;
      customers = Array.isArray(opts.customers) ? opts.customers : [];
      selectedCustomer = customers[0] || '';
      if (custMode === 'catalog') renderCustomerSlot();
    })
    .catch(() => {
      // Non-blocking: Guest mode remains fully functional
    });

  return root;
}
