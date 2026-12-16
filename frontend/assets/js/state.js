/**
 * Lightweight client state store for NEXORA AI.
 */

export const appState = {
  route: 'dashboard',
  health: {
    status: 'checking',
    detail: null,
  },
  theme: {
    preference: 'system',
    resolved: 'light',
  },
  recSessionId: null,
};

export function getRecSessionId() {
  if (appState.recSessionId) return appState.recSessionId;
  try {
    const existing = window.sessionStorage.getItem('nexora_rec_session_id');
    if (existing) {
      appState.recSessionId = existing;
      return existing;
    }
    const created = `WEB_REC_${Math.random().toString(36).slice(2, 14).toUpperCase()}`;
    window.sessionStorage.setItem('nexora_rec_session_id', created);
    appState.recSessionId = created;
    return created;
  } catch {
    appState.recSessionId = `WEB_REC_${Date.now().toString(36).toUpperCase()}`;
    return appState.recSessionId;
  }
}
