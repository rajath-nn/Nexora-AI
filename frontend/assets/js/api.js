/**
 * Centralized REST API client for NEXORA AI FastAPI backend.
 */

export const API_ENDPOINTS = Object.freeze({
  health: '/api/health',
  dashboardSummary: '/api/dashboard/summary',
  dashboardAnalytics: '/api/dashboard/analytics',
  recommendationCustomers: '/api/recommendations/customers',
  recommendations: '/api/recommendations',
  nextActionPresets: '/api/next-action/presets',
  nextActionPredict: '/api/next-action/predict',
  assistantChat: '/api/assistant/chat',
  experiments: '/api/experiments',
  experimentsAssign: '/api/experiments/assign',
  experimentsEvents: '/api/experiments/events',
  evaluationRecommendations: '/api/evaluation/recommendations',
  evaluationNextAction: '/api/evaluation/next-action',
});

export class ApiError extends Error {
  constructor(message, { status = 0, code = 'API_ERROR' } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

export async function requestJson(url, { method = 'GET', body = null, timeoutMs = 15000 } = {}) {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);

  const options = {
    method,
    headers: { Accept: 'application/json' },
    signal: controller.signal,
  };

  if (body !== null) {
    options.headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(url, options);
  } catch (err) {
    window.clearTimeout(timer);
    if (err && err.name === 'AbortError') {
      throw new ApiError('Request timed out while waiting for the backend API.', {
        status: 408,
        code: 'TIMEOUT',
      });
    }
    throw new ApiError('Unable to reach the NEXORA AI backend server.', {
      status: 0,
      code: 'NETWORK_ERROR',
    });
  }

  window.clearTimeout(timer);

  let data = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    try {
      data = await response.json();
    } catch {
      throw new ApiError('Received malformed JSON from the backend API.', {
        status: response.status,
        code: 'INVALID_JSON',
      });
    }
  } else {
    const text = await response.text();
    if (!response.ok) {
      throw new ApiError(`Backend returned HTTP ${response.status}.`, {
        status: response.status,
        code: 'HTTP_ERROR',
      });
    }
    try {
      data = JSON.parse(text);
    } catch {
      throw new ApiError('Unexpected non-JSON response from backend.', {
        status: response.status,
        code: 'INVALID_JSON',
      });
    }
  }

  if (!response.ok) {
    const detail = data && typeof data.detail === 'string'
      ? data.detail
      : `Request failed with HTTP ${response.status}.`;
    throw new ApiError(detail, { status: response.status, code: 'HTTP_ERROR' });
  }

  return data;
}

export const apiClient = {
  getHealth: () => requestJson(API_ENDPOINTS.health, { timeoutMs: 8000 }),
  getDashboardSummary: () => requestJson(API_ENDPOINTS.dashboardSummary),
  getDashboardAnalytics: () => requestJson(API_ENDPOINTS.dashboardAnalytics),
  getRecommendationOptions: (limit = 500) =>
    requestJson(`${API_ENDPOINTS.recommendationCustomers}?limit=${encodeURIComponent(limit)}`),
  getCustomerProfile: (customerId) =>
    requestJson(`${API_ENDPOINTS.recommendations}?customer_id=${encodeURIComponent(customerId)}`),
  generateRecommendations: (payload) =>
    requestJson(API_ENDPOINTS.recommendations, { method: 'POST', body: payload }),
  getNextActionPresets: () => requestJson(API_ENDPOINTS.nextActionPresets),
  predictNextAction: (payload) =>
    requestJson(API_ENDPOINTS.nextActionPredict, { method: 'POST', body: payload }),
  assistantChat: (payload) =>
    requestJson(API_ENDPOINTS.assistantChat, { method: 'POST', body: payload, timeoutMs: 30000 }),
  getExperiments: () => requestJson(API_ENDPOINTS.experiments),
  createExperiment: (payload) =>
    requestJson(API_ENDPOINTS.experiments, { method: 'POST', body: payload }),
  assignExperimentVariant: (payload) =>
    requestJson(API_ENDPOINTS.experimentsAssign, { method: 'POST', body: payload }),
  logExperimentEvent: (payload) =>
    requestJson(API_ENDPOINTS.experimentsEvents, { method: 'POST', body: payload }),
  getExperimentResults: (experimentName, isSynthetic = 'all') =>
    requestJson(
      `${API_ENDPOINTS.experiments}/${encodeURIComponent(experimentName)}/results?is_synthetic=${encodeURIComponent(isSynthetic)}`
    ),
  getRecommendationEvaluation: () => requestJson(API_ENDPOINTS.evaluationRecommendations),
  getNextActionEvaluation: () => requestJson(API_ENDPOINTS.evaluationNextAction),
};
