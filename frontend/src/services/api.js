const API_BASE = '/api'

let authToken = localStorage.getItem('forge_token') || ''

export function setToken(token) {
  authToken = token
  if (token) localStorage.setItem('forge_token', token)
  else localStorage.removeItem('forge_token')
}

export function getToken() {
  return authToken
}

async function request(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }
  if (authToken) headers.Authorization = `Bearer ${authToken}`
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  return res.json()
}

export const api = {
  login: (email, password) =>
    request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  setupWorkspace: (payload) =>
    request('/workspace/setup', { method: 'POST', body: JSON.stringify(payload) }),
  dashboard: () => request('/dashboard'),
  diagnose: (query) =>
    request('/diagnose', { method: 'POST', body: JSON.stringify({ query }) }),
  listChanges: () => request('/changes'),
  createDryRun: (payload) =>
    request('/changes/dry-run', { method: 'POST', body: JSON.stringify(payload) }),
  approveChange: (id) => request(`/changes/${id}/approve`, { method: 'POST' }),
  rejectChange: (id) => request(`/changes/${id}/reject`, { method: 'POST' }),
  grantWriteAccess: () =>
    request('/write-grants', {
      method: 'POST',
      body: JSON.stringify({ environment: 'test', scope: 'test-site-fixes', duration_minutes: 30 }),
    }),
  executeChange: (id) => request(`/changes/${id}/execute`, { method: 'POST' }),
  audit: () => request('/audit'),
  requirements: () => request('/requirements'),
  uploadRequirement: (text, source) =>
    request('/requirements/upload', { method: 'POST', body: JSON.stringify({ text, source }) }),
  migration: () => request('/migration'),
  askData: (question) =>
    request('/reports/ask', { method: 'POST', body: JSON.stringify({ question }) }),
}
