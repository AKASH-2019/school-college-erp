import { useEffect, useMemo, useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { ChevronRight, Search, X } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import MenuIcon from '../MenuIcon'
import { cx } from '../ui'

const APP_NAME = import.meta.env.VITE_APP_NAME || 'School ERP'

/** Codes of every ancestor group leading to the menu whose path matches. */
function ancestorsOf(nodes, path, trail = []) {
  for (const n of nodes) {
    if (n.children?.length) {
      const found = ancestorsOf(n.children, path, [...trail, n.code])
      if (found) return found
    } else if (n.path === path) {
      return trail
    }
  }
  return null
}

/** Keep leaves whose name matches q, and the groups containing them. */
function filterTree(nodes, q) {
  const out = []
  for (const n of nodes) {
    if (n.children?.length) {
      const kids = n.name.toLowerCase().includes(q) ? n.children : filterTree(n.children, q)
      if (kids.length) out.push({ ...n, children: kids })
    } else if (n.name.toLowerCase().includes(q)) {
      out.push(n)
    }
  }
  return out
}

function allGroupCodes(nodes, out = new Set()) {
  for (const n of nodes) if (n.children?.length) { out.add(n.code); allGroupCodes(n.children, out) }
  return out
}

function MenuNode({ node, depth, open, toggle }) {
  const isGroup = node.children?.length > 0
  const pad = { paddingLeft: `${0.75 + depth * 0.85}rem` }

  if (isGroup) {
    const expanded = open.has(node.code)
    return (
      <li>
        <button
          onClick={() => toggle(node.code)}
          style={pad}
          className={cx(
            'group flex w-full items-center gap-2.5 rounded-lg py-2 pr-2 text-left text-[13px] transition',
            depth === 0 ? 'font-medium text-ink-300 hover:bg-ink-800 hover:text-white' : 'text-ink-400 hover:text-white',
            expanded && depth === 0 && 'text-white',
          )}
          aria-expanded={expanded}
        >
          {depth === 0 && <MenuIcon name={node.icon} className="size-[18px] shrink-0 opacity-80" />}
          <span className="flex-1 truncate">{node.name}</span>
          <ChevronRight className={cx('size-4 shrink-0 opacity-50 transition-transform', expanded && 'rotate-90')} />
        </button>
        {expanded && (
          <ul className={cx('mt-0.5 space-y-0.5', depth === 0 && 'mb-1')}>
            {node.children.map((c) => (
              <MenuNode key={c.code} node={c} depth={depth + 1} open={open} toggle={toggle} />
            ))}
          </ul>
        )}
      </li>
    )
  }

  return (
    <li>
      <NavLink
        to={node.path}
        end
        style={pad}
        className={({ isActive }) =>
          cx(
            'flex items-center gap-2.5 rounded-lg py-1.5 pr-2 text-[13px] transition',
            isActive
              ? 'bg-brand-600/15 font-medium text-white shadow-[inset_2px_0_0] shadow-accent-400'
              : depth === 0
                ? 'font-medium text-ink-300 hover:bg-ink-800 hover:text-white'
                : 'text-ink-400 hover:text-white',
            depth === 0 && 'py-2',
          )
        }
      >
        {depth === 0 ? (
          <MenuIcon name={node.icon} className="size-[18px] shrink-0 opacity-80" />
        ) : (
          <span className="size-1 shrink-0 rounded-full bg-current opacity-50" />
        )}
        <span className="flex-1 truncate">{node.name}</span>
        {!node.is_implemented && <span className="text-[10px] uppercase tracking-wide text-ink-400/70">soon</span>}
      </NavLink>
    </li>
  )
}

export default function Sidebar({ mobileOpen, onClose }) {
  const { menus, user } = useAuth()
  const { pathname } = useLocation()
  const [open, setOpen] = useState(() => new Set())
  const [query, setQuery] = useState('')

  // expand the groups that lead to the current page
  useEffect(() => {
    const trail = ancestorsOf(menus, pathname)
    if (trail?.length) setOpen((prev) => new Set([...prev, ...trail]))
  }, [pathname, menus])

  const q = query.trim().toLowerCase()
  const visible = useMemo(() => (q ? filterTree(menus, q) : menus), [menus, q])
  const openSet = useMemo(() => (q ? allGroupCodes(visible) : open), [q, visible, open])

  const toggle = (code) =>
    setOpen((prev) => {
      const next = new Set(prev)
      next.has(code) ? next.delete(code) : next.add(code)
      return next
    })

  const portalLabel = user?.user_type === 'staff' ? user?.role_name : `${user?.user_type} portal`

  return (
    <>
      {mobileOpen && <div className="fixed inset-0 z-30 bg-ink-950/60 lg:hidden" onClick={onClose} />}
      <aside
        className={cx(
          'fixed inset-y-0 left-0 z-40 flex w-72 flex-col bg-ink-900 transition-transform lg:translate-x-0',
          mobileOpen ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex h-16 items-center gap-3 border-b border-ink-800 px-5">
          <div className="grid size-9 place-items-center rounded-lg bg-brand-600 font-bold text-white">
            {APP_NAME.charAt(0)}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-white">{APP_NAME}</p>
            <p className="truncate text-xs capitalize text-ink-400">{portalLabel}</p>
          </div>
          <button onClick={onClose} className="text-ink-400 hover:text-white lg:hidden" aria-label="Close menu">
            <X className="size-5" />
          </button>
        </div>

        {user?.user_type === 'staff' && (
          <div className="px-3 pt-3">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-400" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Find a menu…"
                className="w-full rounded-lg border border-ink-700 bg-ink-800 py-2 pl-9 pr-3 text-sm text-white placeholder:text-ink-400 focus:border-brand-500 focus:outline-none"
              />
            </div>
          </div>
        )}

        <nav className="scroll-thin flex-1 overflow-y-auto px-3 py-3" onClick={(e) => e.target.closest('a') && onClose()}>
          <ul className="space-y-0.5">
            {visible.map((n) => (
              <MenuNode key={n.code} node={n} depth={0} open={openSet} toggle={toggle} />
            ))}
          </ul>
          {q && !visible.length && <p className="px-3 py-6 text-center text-sm text-ink-400">No menu matches “{query}”.</p>}
        </nav>
      </aside>
    </>
  )
}
