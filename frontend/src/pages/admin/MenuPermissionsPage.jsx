import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ChevronRight, Lock, Save } from 'lucide-react'
import api, { parseError } from '../../api/client'
import { useAuth } from '../../auth/AuthContext'
import useLookups from '../../components/useLookups'
import MenuIcon from '../../components/MenuIcon'
import { Button, Card, PageHeader, Select, Spinner, cx, useToast } from '../../components/ui'

const FLAGS = ['can_view', 'can_add', 'can_edit', 'can_delete']
const FLAG_LABEL = { can_view: 'View', can_add: 'Add', can_edit: 'Edit', can_delete: 'Delete' }

function leaves(node, out = []) {
  if (node.children?.length) node.children.forEach((c) => leaves(c, out))
  else out.push(node)
  return out
}

/** Tri-state checkbox for "all screens in this group have <flag>". */
function GroupBox({ items, flag, values, onChange, disabled }) {
  const on = items.filter((l) => values[l.id]?.[flag]).length
  return (
    <input
      type="checkbox"
      className="size-4 accent-brand-600"
      disabled={disabled}
      checked={on === items.length && items.length > 0}
      ref={(el) => el && (el.indeterminate = on > 0 && on < items.length)}
      onChange={(e) => onChange(items, flag, e.target.checked)}
    />
  )
}

function Rows({ nodes, depth, values, setFlags, disabled, open, toggle }) {
  return nodes.map((n) => {
    if (n.children?.length) {
      const items = leaves(n)
      const expanded = open.has(n.code)
      return (
        <FragmentGroup key={n.code}>
          <tr className={cx(depth === 0 ? 'bg-slate-50' : 'bg-white')}>
            <td className="px-4 py-2.5" style={{ paddingLeft: `${1 + depth * 1.25}rem` }}>
              <button onClick={() => toggle(n.code)} className="flex items-center gap-2 text-left font-medium text-slate-800">
                <ChevronRight className={cx('size-4 text-slate-400 transition-transform', expanded && 'rotate-90')} />
                {depth === 0 && <MenuIcon name={n.icon} className="size-4 text-slate-500" />}
                {n.name}
                <span className="text-xs font-normal text-slate-400">({items.length})</span>
              </button>
            </td>
            {FLAGS.map((f) => (
              <td key={f} className="px-3 py-2.5 text-center">
                <GroupBox items={items} flag={f} values={values} onChange={setFlags} disabled={disabled} />
              </td>
            ))}
          </tr>
          {expanded && (
            <Rows nodes={n.children} depth={depth + 1} values={values} setFlags={setFlags} disabled={disabled} open={open} toggle={toggle} />
          )}
        </FragmentGroup>
      )
    }
    return (
      <tr key={n.code} className="hover:bg-brand-50/40">
        <td className="px-4 py-2 text-slate-700" style={{ paddingLeft: `${2.4 + depth * 1.25}rem` }}>
          {n.name}
          {!n.is_implemented && <span className="ml-2 text-[10px] uppercase tracking-wide text-slate-400">soon</span>}
        </td>
        {FLAGS.map((f) => (
          <td key={f} className="px-3 py-2 text-center">
            <input
              type="checkbox"
              className="size-4 accent-brand-600"
              disabled={disabled}
              checked={!!values[n.id]?.[f]}
              onChange={(e) => setFlags([n], f, e.target.checked)}
            />
          </td>
        ))}
      </tr>
    )
  })
}

function FragmentGroup({ children }) {
  return <>{children}</>
}

export default function MenuPermissionsPage() {
  const { can, reload, user } = useAuth()
  const toast = useToast()
  const [params, setParams] = useSearchParams()
  const { roles = [] } = useLookups(['roles'])
  const roleId = params.get('role') || ''

  const [data, setData] = useState(null)
  const [values, setValues] = useState({})
  const [dirty, setDirty] = useState(false)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [open, setOpen] = useState(new Set())

  useEffect(() => {
    if (!roleId) { setData(null); return }
    setLoading(true)
    api.get(`/roles/${roleId}/permissions/`)
      .then(({ data }) => {
        setData(data)
        const v = {}
        data.tree.forEach((m) => leaves(m).forEach((l) => { v[l.id] = Object.fromEntries(FLAGS.map((f) => [f, l[f]])) }))
        setValues(v)
        setDirty(false)
      })
      .catch((e) => toast(parseError(e).message, 'error'))
      .finally(() => setLoading(false))
  }, [roleId, toast])

  const setFlags = (items, flag, checked) => {
    setValues((prev) => {
      const next = { ...prev }
      for (const l of items) {
        const row = { ...next[l.id], [flag]: checked }
        if (checked && flag !== 'can_view') row.can_view = true // any action implies view
        if (!checked && flag === 'can_view') FLAGS.forEach((f) => (row[f] = false)) // no view = nothing
        next[l.id] = row
      }
      return next
    })
    setDirty(true)
  }

  const save = async () => {
    setSaving(true)
    try {
      const payload = Object.entries(values).map(([menu, f]) => ({ menu: Number(menu), ...f }))
      await api.put(`/roles/${roleId}/permissions/`, payload)
      toast('Permissions saved')
      setDirty(false)
      if (String(user.role) === String(roleId)) reload() // refresh my own sidebar
    } catch (e) {
      toast(parseError(e).message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const toggle = (code) => setOpen((p) => { const n = new Set(p); n.has(code) ? n.delete(code) : n.add(code); return n })
  const locked = data?.role?.is_super_admin || !can('master-settings.menu-permission', 'edit')
  const allCodes = useMemo(() => {
    const s = new Set()
    const walk = (ns) => ns.forEach((n) => { if (n.children?.length) { s.add(n.code); walk(n.children) } })
    data && walk(data.tree)
    return s
  }, [data])

  return (
    <>
      <PageHeader
        title="Menu Permission"
        breadcrumb="Master Settings"
        subtitle="Choose a role, then tick what it can view, add, edit and delete."
        actions={
          roleId && !locked && (
            <Button icon={Save} onClick={save} loading={saving} disabled={!dirty}>Save permissions</Button>
          )
        }
      />

      <Card className="mb-4 flex flex-col gap-3 p-4 sm:flex-row sm:items-center">
        <Select className="sm:w-72" value={roleId} onChange={(e) => setParams(e.target.value ? { role: e.target.value } : {})}>
          <option value="">— Select a role —</option>
          {roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
        </Select>
        {data && (
          <div className="flex gap-2 text-sm">
            <button className="text-brand-700 hover:underline" onClick={() => setOpen(new Set(allCodes))}>Expand all</button>
            <span className="text-slate-300">|</span>
            <button className="text-brand-700 hover:underline" onClick={() => setOpen(new Set())}>Collapse all</button>
          </div>
        )}
        {dirty && <span className="text-sm text-amber-600 sm:ml-auto">Unsaved changes</span>}
      </Card>

      {data?.role?.is_super_admin && (
        <div className="mb-4 flex items-center gap-2 rounded-lg border border-violet-200 bg-violet-50 px-4 py-3 text-sm text-violet-800">
          <Lock className="size-4" /> Super Admin always has full access. These permissions can't be changed.
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-20"><Spinner /></div>
      ) : data ? (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <th className="px-4 py-3">Menu</th>
                  {FLAGS.map((f) => <th key={f} className="w-20 px-3 py-3 text-center">{FLAG_LABEL[f]}</th>)}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                <Rows nodes={data.tree} depth={0} values={values} setFlags={setFlags} disabled={locked} open={open} toggle={toggle} />
              </tbody>
            </table>
          </div>
        </Card>
      ) : (
        <Card className="p-12 text-center text-slate-500">Select a role to see and edit its permissions.</Card>
      )}
    </>
  )
}
