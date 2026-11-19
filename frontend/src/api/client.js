import axios from 'axios'

const TOKEN_KEY = 'erp_access'
const REFRESH_KEY = 'erp_refresh'

export const tokens = {
  get access() { return localStorage.getItem(TOKEN_KEY) },
  get refresh() { return localStorage.getItem(REFRESH_KEY) },
  set({ access, refresh }) {
    if (access) localStorage.setItem(TOKEN_KEY, access)
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh)
  },
  clear() {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(REFRESH_KEY)
  },
}

const baseURL = (import.meta.env.VITE_API_URL || '') + '/api'

const api = axios.create({ baseURL })

api.interceptors.request.use((config) => {
  const t = tokens.access
  if (t) config.headers.Authorization = `Bearer ${t}`
  return config
})

// On a 401, try one refresh, then replay queued requests.
let refreshing = null

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    const status = error.response?.status
    const isAuthCall = original?.url?.startsWith('/auth/login') || original?.url?.startsWith('/auth/refresh')

    if (status === 401 && !original._retry && !isAuthCall && tokens.refresh) {
      original._retry = true
      try {
        refreshing ??= axios
          .post(`${baseURL}/auth/refresh/`, { refresh: tokens.refresh })
          .then((r) => tokens.set(r.data))
          .finally(() => { refreshing = null })
        await refreshing
        original.headers.Authorization = `Bearer ${tokens.access}`
        return api(original)
      } catch {
        tokens.clear()
        window.dispatchEvent(new Event('erp:logout'))
      }
    }
    return Promise.reject(error)
  },
)

/** Turn a DRF error response into { message, fields } */
export function parseError(err) {
  const data = err?.response?.data
  if (!data) return { message: err?.message || 'Network error', fields: {} }
  if (typeof data === 'string') return { message: 'Server error', fields: {} }
  if (Array.isArray(data)) return { message: data.join(' '), fields: {} }
  const fields = {}
  let message = data.detail || ''
  for (const [k, v] of Object.entries(data)) {
    if (k === 'detail') continue
    const text = Array.isArray(v) ? v.join(' ') : typeof v === 'string' ? v : JSON.stringify(v)
    if (k === 'non_field_errors') message = text
    else fields[k] = text
  }
  if (!message && Object.keys(fields).length) message = 'Please fix the highlighted fields.'
  return { message: message || 'Something went wrong', fields }
}

export default api
