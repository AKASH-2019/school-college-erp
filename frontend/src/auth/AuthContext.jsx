import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import api, { tokens } from '../api/client'

const AuthContext = createContext(null)

function flatten(nodes, out = []) {
  for (const n of nodes) {
    if (n.children?.length) flatten(n.children, out)
    else out.push(n)
  }
  return out
}

export function AuthProvider({ children }) {
  const [state, setState] = useState({ loading: true, user: null, menus: [], permissions: {} })

  const loadMe = useCallback(async () => {
    if (!tokens.access) {
      setState({ loading: false, user: null, menus: [], permissions: {} })
      return
    }
    try {
      const { data } = await api.get('/auth/me/')
      setState({ loading: false, ...data })
    } catch {
      tokens.clear()
      setState({ loading: false, user: null, menus: [], permissions: {} })
    }
  }, [])

  useEffect(() => { loadMe() }, [loadMe])

  const logout = useCallback(() => {
    tokens.clear()
    setState({ loading: false, user: null, menus: [], permissions: {} })
  }, [])

  useEffect(() => {
    window.addEventListener('erp:logout', logout)
    return () => window.removeEventListener('erp:logout', logout)
  }, [logout])

  const login = useCallback(async (username, password) => {
    const { data } = await api.post('/auth/login/', { username, password })
    tokens.set(data)
    await loadMe()
  }, [loadMe])

  const value = useMemo(() => {
    const flatMenus = flatten(state.menus)
    return {
      ...state,
      flatMenus,
      login,
      logout,
      reload: loadMe,
      /** can('basic-settings.class-list', 'add') */
      can: (code, flag = 'view') => !!state.permissions?.[code]?.[flag],
      menuByPath: (path) => flatMenus.find((m) => m.path === path),
    }
  }, [state, login, logout, loadMe])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
