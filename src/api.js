const BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8001'

async function request(path, options = {}) {
  const token = localStorage.getItem('token')
  const res = await fetch(BASE + path, {
    method: options.method || 'GET',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: 'Bearer ' + token } : {}),
    },
    body: options.body ? JSON.stringify(options.body) : undefined,
  })
  const data = await res.json().catch(() => null)
  if (res.status === 401 && token) {
    // session expired: clear it and reload so the login screen appears
    localStorage.removeItem('token')
    window.location.reload()
  }
  if (!res.ok) {
    throw new Error(typeof data?.detail === 'string' ? data.detail : 'Request failed (' + res.status + ')')
  }
  return data
}

export const signup = (name, email, password) =>
  request('/auth/signup', { method: 'POST', body: { name, email, password } })
export const login = (email, password) =>
  request('/auth/login', { method: 'POST', body: { email, password } })
export const getMe = () => request('/auth/me')
export const startAnalysis = (idea_text) =>
  request('/analyses', { method: 'POST', body: { idea_text } })
export const getAnalysis = (id) => request('/analyses/' + id)
export const getStatus = (id) => request('/analyses/' + id + '/status')
export const listAnalyses = () => request('/analyses')
export const getStats = () => request('/stats')
