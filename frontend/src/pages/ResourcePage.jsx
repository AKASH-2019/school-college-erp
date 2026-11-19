import { useMemo } from 'react'
import { useLocation } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import CrudPage from '../components/CrudPage'
import SCREENS from '../screens'
import { ComingSoonPage } from './StatusPages'

/** Finds the top-level module name for a menu code, for the breadcrumb. */
function moduleName(menus, code) {
  const top = code.split('.')[0]
  return menus.find((m) => m.code === top)?.name
}

export default function ResourcePage() {
  const { pathname } = useLocation()
  const { menuByPath, menus } = useAuth()
  const menu = menuByPath(pathname)
  const base = menu && SCREENS[menu.code]

  // stable per screen, so CrudPage resets only when the screen changes
  const config = useMemo(
    () => base && { ...base, title: base.title || menu.name, menuCode: menu.code, breadcrumb: moduleName(menus, menu.code) },
    [base, menu, menus],
  )

  if (!config) return <ComingSoonPage />
  if (config.component) {
    const C = config.component
    return <C key={menu.code} config={config} />
  }
  return <CrudPage key={menu.code} config={config} autoOpenCreate={!!config.autoCreate} />
}
