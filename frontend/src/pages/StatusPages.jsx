import { Link, useLocation } from 'react-router-dom'
import { Construction, ShieldOff } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { Card } from '../components/ui'

function Shell({ icon: Icon, tone, title, children }) {
  return (
    <Card className="mx-auto mt-10 max-w-lg p-10 text-center">
      <div className={`mx-auto mb-5 grid size-14 place-items-center rounded-full ${tone}`}><Icon className="size-7" /></div>
      <h1 className="text-xl font-semibold text-slate-900">{title}</h1>
      <div className="mt-2 text-sm text-slate-500">{children}</div>
      <Link to="/" className="mt-6 inline-block text-sm font-medium text-brand-700 hover:underline">Back to dashboard</Link>
    </Card>
  )
}

/** Shown for menus that exist and are permitted but whose screen isn't built yet. */
export function ComingSoonPage() {
  const { pathname } = useLocation()
  const { menuByPath } = useAuth()
  const menu = menuByPath(pathname)
  return (
    <Shell icon={Construction} tone="bg-amber-50 text-amber-600" title={menu?.name || 'Coming soon'}>
      This screen is part of the plan but hasn't been built yet.
      {menu && <p className="mt-3"><code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">{menu.code}</code></p>}
    </Shell>
  )
}

export function ForbiddenPage() {
  return (
    <Shell icon={ShieldOff} tone="bg-rose-50 text-rose-600" title="No access">
      Your role doesn't have permission to open this page. Ask an administrator if you need it.
    </Shell>
  )
}

export function NotFoundPage() {
  return (
    <Shell icon={ShieldOff} tone="bg-slate-100 text-slate-500" title="Page not found">
      The page you're looking for doesn't exist.
    </Shell>
  )
}
