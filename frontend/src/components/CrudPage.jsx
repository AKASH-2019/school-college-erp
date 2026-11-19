import { useCallback, useEffect, useMemo, useState } from 'react'
import { ChevronLeft, ChevronRight, Download, Pencil, Plus, RotateCcw, Search, SlidersHorizontal, Trash2 } from 'lucide-react'
import api, { parseError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import useLookups, { invalidateLookups } from './useLookups'
import {
  Badge, Button, Card, Checkbox, ConfirmDialog, Field, Input, Modal, PageHeader, Select, Spinner, Textarea, cx, useToast,
} from './ui'

/**
 * Generic list + search + filter + create/edit/delete (+ row actions) screen.
 *
 * config = {
 *   title, subtitle, breadcrumb, singular,
 *   menuCode,                       // permission key (screen code)
 *   endpoint: '/hr/employees/',
 *   fixedParams: { kind: 'issue' }, // always sent when listing, and pre-filled on create
 *   initialFilters: { status: 'pending' },
 *   ordering: '-date',
 *   columns: [{ key, label, render?(row), total?: true }],
 *   fields:  [{ name, label, type, required, options?, lookup?, optionFilter?(opt, form), showIf?(form), hint?, colSpan? }],
 *   filters: [{ name, label, type?: 'select'|'date'|'boolean', options?, lookup? }],
 *   rowActions: [{ name: 'approve', label: 'Approve', show?(row), tone?: 'green'|'red'|'blue', confirm?: 'text' }],
 *   defaults: {} | () => ({}),
 *   readOnly, noCreate, noEdit, noDelete,
 *   itemLabel: (row) => string,
 * }
 * Field types: text | number | date | time | email | password | textarea | checkbox | select | multiselect
 */
const PAGE_SIZE = 20

const resolve = (v) => (typeof v === 'function' ? v() : v || {})

export default function CrudPage({ config, autoOpenCreate = false }) {
  const { can } = useAuth()
  const toast = useToast()
  const ro = !!config.readOnly
  const perms = {
    add: !ro && !config.noCreate && (can(config.menuCode, 'add') || (config.createMenuCode && can(config.createMenuCode, 'add'))),
    edit: !ro && !config.noEdit && can(config.menuCode, 'edit'),
    delete: !ro && !config.noDelete && can(config.menuCode, 'delete'),
    act: can(config.menuCode, 'edit'),
  }

  // every lookup key used by fields and filters is fetched in one request
  const lookupKeys = useMemo(() => {
    const ks = new Set(config.lookups || [])
    for (const f of [...(config.fields || []), ...(config.filters || [])]) if (f.lookup) ks.add(f.lookup)
    return [...ks]
  }, [config])
  const lookups = useLookups(lookupKeys)

  const fixed = useMemo(() => resolve(config.fixedParams), [config])

  const [rows, setRows] = useState([])
  const [count, setCount] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [filters, setFilters] = useState(() => resolve(config.initialFilters))
  const [showFilters, setShowFilters] = useState(true)
  const [loading, setLoading] = useState(true)
  const [reloadKey, setReloadKey] = useState(0)

  const [editing, setEditing] = useState(null) // null = closed, {} = new, row = edit
  const [form, setForm] = useState({})
  const [errors, setErrors] = useState({})
  const [saving, setSaving] = useState(false)
  const [confirm, setConfirm] = useState(null) // { title, message, label, run }
  const [busy, setBusy] = useState(false)

  // reset when navigating between screens that share this component
  useEffect(() => {
    setPage(1)
    setSearch('')
    setFilters(resolve(config.initialFilters))
    setEditing(null)
  }, [config])

  const buildParams = useCallback(
    (extra = {}) => {
      const p = { search: search || undefined, ordering: config.ordering, ...filters, ...fixed, ...extra }
      Object.keys(p).forEach((k) => (p[k] === '' || p[k] === undefined || p[k] === null) && delete p[k])
      return p
    },
    [search, filters, fixed, config.ordering],
  )

  useEffect(() => {
    let alive = true
    const t = setTimeout(async () => {
      setLoading(true)
      try {
        const { data } = await api.get(config.endpoint, { params: buildParams({ page }) })
        if (!alive) return
        setRows(data.results ?? data)
        setCount(data.count ?? (data.results ?? data).length)
      } catch (e) {
        if (alive) toast(parseError(e).message, 'error')
      } finally {
        if (alive) setLoading(false)
      }
    }, search ? 300 : 0)
    return () => { alive = false; clearTimeout(t) }
  }, [config.endpoint, buildParams, page, search, reloadKey, toast])

  const reload = () => setReloadKey((k) => k + 1)

  const optionsFor = useCallback(
    (f, formValues) => {
      let opts = f.options || (lookups[f.lookup] || []).map((o) => ({ ...o, value: o.id, label: o.name }))
      if (f.optionFilter && formValues) opts = opts.filter((o) => f.optionFilter(o, formValues))
      return opts
    },
    [lookups],
  )

  const openCreate = useCallback(() => {
    const fixedForForm = {}
    for (const [k, v] of Object.entries(fixed)) if (!k.includes('__')) fixedForForm[k] = v
    setForm({ ...resolve(config.defaults), ...fixedForForm })
    setErrors({})
    setEditing({})
  }, [config, fixed])

  useEffect(() => {
    if (autoOpenCreate && perms.add) openCreate()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoOpenCreate, perms.add, config])

  const openEdit = (row) => {
    const values = {}
    for (const f of config.fields) values[f.name] = row[f.name] ?? (f.type === 'multiselect' ? [] : f.type === 'checkbox' ? false : '')
    setForm(values)
    setErrors({})
    setEditing(row)
  }

  const isNew = editing && !editing.id
  const visibleFields = useMemo(
    () => (config.fields || []).filter((f) => !(f.showIf && !f.showIf(form)) && !(f.createOnly && !isNew)),
    [config.fields, form, isNew],
  )

  const save = async (e) => {
    e.preventDefault()
    setSaving(true)
    setErrors({})
    const payload = {}
    for (const f of visibleFields) {
      let v = form[f.name]
      if ((f.type === 'number' || f.type === 'select' || f.type === 'date' || f.type === 'time') && v === '') {
        if (f.nullable === false) continue
        v = null
      }
      if (f.editOnlyOptional && !isNew && !v) continue
      payload[f.name] = v
    }
    // hidden-but-fixed values (e.g. voucher_type on a "Cash Payment" screen)
    for (const [k, v] of Object.entries(fixed)) if (!k.includes('__') && !(k in payload) && isNew) payload[k] = v
    try {
      if (isNew) await api.post(config.endpoint, payload)
      else await api.patch(`${config.endpoint}${editing.id}/`, payload)
      toast(isNew ? `${config.singular || 'Record'} created` : 'Changes saved')
      invalidateLookups()
      setEditing(null)
      reload()
    } catch (err) {
      const { message, fields } = parseError(err)
      setErrors({ ...fields, _form: message })
    } finally {
      setSaving(false)
    }
  }

  const runAction = async (row, a) => {
    setBusy(true)
    try {
      await api.post(`${config.endpoint}${row.id}/${a.name.replace(/_/g, '-')}/`)
      toast(`${a.label} done`)
      reload()
    } catch (err) {
      toast(parseError(err).message, 'error')
    } finally {
      setBusy(false)
      setConfirm(null)
    }
  }

  const askDelete = (row) =>
    setConfirm({
      title: 'Delete record?',
      message: <>Delete <b>{config.itemLabel ? config.itemLabel(row) : row.name || row.title || `#${row.id}`}</b>? This can't be undone.</>,
      label: 'Delete',
      run: async () => {
        setBusy(true)
        try {
          await api.delete(`${config.endpoint}${row.id}/`)
          toast('Deleted')
          invalidateLookups()
          if (rows.length === 1 && page > 1) setPage((p) => p - 1)
          else reload()
        } catch (err) {
          toast(parseError(err).message, 'error')
        } finally {
          setBusy(false)
          setConfirm(null)
        }
      },
    })

  const exportCsv = async () => {
    try {
      const { data } = await api.get(config.endpoint, { params: buildParams({ page: 1, page_size: 500 }) })
      const list = data.results ?? data
      const cols = config.columns
      const text = (row, c) => {
        if (c.csv) return c.csv(row)
        const v = row[`${c.key}_label`] ?? row[`${c.key}_display`] ?? row[c.key]
        return Array.isArray(v) ? v.join('; ') : v ?? ''
      }
      const esc = (v) => `"${String(v).replace(/"/g, '""')}"`
      const csv = [cols.map((c) => esc(c.label)).join(','), ...list.map((r) => cols.map((c) => esc(text(r, c))).join(','))].join('\n')
      const url = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv' }))
      const a = Object.assign(document.createElement('a'), { href: url, download: `${(config.title || 'export').replace(/\W+/g, '-')}.csv` })
      a.click()
      URL.revokeObjectURL(url)
      if (count > 500) toast('Exported the first 500 rows', 'success')
    } catch (e) {
      toast(parseError(e).message, 'error')
    }
  }

  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE))
  const actions = (config.rowActions || []).filter(() => perms.act)
  const showActionsCol = perms.edit || perms.delete || actions.length > 0
  const activeFilterCount = Object.values(filters).filter((v) => v !== '' && v !== undefined).length
  const totalsCols = config.columns.filter((c) => c.total)

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }))

  function renderInput(f) {
    const common = { id: f.name, error: errors[f.name], value: form[f.name] ?? '', onChange: (e) => set(f.name, e.target.value) }
    switch (f.type) {
      case 'textarea':
        return <Textarea {...common} />
      case 'checkbox':
        return <Checkbox label={f.label} checked={!!form[f.name]} onChange={(e) => set(f.name, e.target.checked)} />
      case 'select':
        return (
          <Select {...common}>
            <option value="">— Select —</option>
            {optionsFor(f, form).map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
          </Select>
        )
      case 'multiselect': {
        const selected = new Set((form[f.name] || []).map(Number))
        const opts = optionsFor(f, form)
        return (
          <div className={`max-h-44 overflow-y-auto rounded-lg border p-2 ${errors[f.name] ? 'border-rose-400' : 'border-slate-300'}`}>
            {opts.length === 0 && <p className="p-1 text-sm text-slate-400">Nothing to choose yet.</p>}
            <div className="grid grid-cols-2 gap-1.5">
              {opts.map((o) => (
                <Checkbox
                  key={o.value}
                  label={o.label}
                  checked={selected.has(Number(o.value))}
                  onChange={(e) => {
                    const next = new Set(selected)
                    e.target.checked ? next.add(Number(o.value)) : next.delete(Number(o.value))
                    set(f.name, [...next])
                  }}
                />
              ))}
            </div>
          </div>
        )
      }
      default:
        return (
          <Input
            type={f.type || 'text'}
            step={f.type === 'number' ? f.step || 'any' : undefined}
            {...common}
            autoComplete={f.type === 'password' ? 'new-password' : undefined}
          />
        )
    }
  }

  function renderFilter(f) {
    const value = filters[f.name] ?? ''
    const onChange = (e) => { setFilters((x) => ({ ...x, [f.name]: e.target.value })); setPage(1) }
    if (f.type === 'date') {
      return (
        <label key={f.name} className="flex items-center gap-2 text-xs text-slate-500">
          <span className="whitespace-nowrap">{f.label}</span>
          <Input type="date" className="w-40" value={value} onChange={onChange} />
        </label>
      )
    }
    const opts = f.type === 'boolean' ? [{ value: 'true', label: 'Yes' }, { value: 'false', label: 'No' }] : optionsFor(f)
    return (
      <Select key={f.name} className="w-auto min-w-40 max-w-56" value={value} onChange={onChange}>
        <option value="">{f.label}: All</option>
        {opts.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </Select>
    )
  }

  const toneCls = {
    green: 'text-emerald-700 hover:bg-emerald-50',
    red: 'text-rose-600 hover:bg-rose-50',
    blue: 'text-sky-700 hover:bg-sky-50',
    amber: 'text-amber-700 hover:bg-amber-50',
  }

  return (
    <>
      <PageHeader
        title={config.title}
        subtitle={config.subtitle}
        breadcrumb={config.breadcrumb}
        actions={
          <>
            <Button variant="secondary" icon={Download} onClick={exportCsv} disabled={!count}>Export</Button>
            {perms.add && <Button icon={Plus} onClick={openCreate}>Add {config.singular || 'new'}</Button>}
          </>
        }
      />

      <Card>
        <div className="space-y-3 border-b border-slate-200 p-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-400" />
              <Input className="pl-9" placeholder="Search…" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1) }} />
            </div>
            {config.filters?.length > 0 && (
              <div className="flex gap-2">
                <Button variant="secondary" icon={SlidersHorizontal} onClick={() => setShowFilters((s) => !s)}>
                  Filters{activeFilterCount ? ` (${activeFilterCount})` : ''}
                </Button>
                {activeFilterCount > 0 && (
                  <Button variant="ghost" icon={RotateCcw} onClick={() => { setFilters({}); setPage(1) }}>Clear</Button>
                )}
              </div>
            )}
          </div>
          {showFilters && config.filters?.length > 0 && (
            <div className="flex flex-wrap items-center gap-2">{config.filters.map(renderFilter)}</div>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                <th className="w-12 px-4 py-3">#</th>
                {config.columns.map((c) => <th key={c.key} className={cx('whitespace-nowrap px-4 py-3', c.align === 'right' && 'text-right')}>{c.label}</th>)}
                {showActionsCol && <th className="px-4 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr><td colSpan={99} className="py-16"><div className="flex justify-center"><Spinner /></div></td></tr>
              ) : rows.length === 0 ? (
                <tr>
                  <td colSpan={99} className="px-4 py-16 text-center text-slate-500">
                    {search || activeFilterCount ? 'No records match your search or filters.' : 'No records yet.'}
                  </td>
                </tr>
              ) : (
                rows.map((row, i) => (
                  <tr key={row.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 text-slate-400">{(page - 1) * PAGE_SIZE + i + 1}</td>
                    {config.columns.map((c) => (
                      <td key={c.key} className={cx('px-4 py-3 text-slate-700', c.align === 'right' && 'text-right tabular-nums', c.nowrap && 'whitespace-nowrap')}>
                        {c.render ? c.render(row) : (row[`${c.key}_label`] ?? row[`${c.key}_display`] ?? row[c.key]) ?? '—'}
                      </td>
                    ))}
                    {showActionsCol && (
                      <td className="whitespace-nowrap px-4 py-3 text-right">
                        {actions.filter((a) => !a.show || a.show(row)).map((a) => (
                          <button
                            key={a.name}
                            disabled={busy}
                            onClick={() =>
                              a.confirm
                                ? setConfirm({ title: `${a.label}?`, message: a.confirm, label: a.label, run: () => runAction(row, a) })
                                : runAction(row, a)
                            }
                            className={cx('mr-1 rounded-md px-2 py-1 text-xs font-semibold', toneCls[a.tone || 'blue'])}
                          >
                            {a.label}
                          </button>
                        ))}
                        {perms.edit && (!config.canEdit || config.canEdit(row)) && (
                          <button onClick={() => openEdit(row)} className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-brand-700" title="Edit">
                            <Pencil className="size-4" />
                          </button>
                        )}
                        {perms.delete && (!config.canEdit || config.canEdit(row)) && (
                          <button onClick={() => askDelete(row)} className="ml-1 rounded-md p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600" title="Delete">
                            <Trash2 className="size-4" />
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
            {!loading && rows.length > 0 && totalsCols.length > 0 && (
              <tfoot>
                <tr className="border-t-2 border-slate-200 bg-slate-50 font-semibold text-slate-800">
                  <td className="px-4 py-3 text-xs uppercase text-slate-500">Page total</td>
                  {config.columns.map((c) => (
                    <td key={c.key} className={cx('px-4 py-3', c.align === 'right' && 'text-right tabular-nums')}>
                      {c.total ? fmtNum(rows.reduce((s, r) => s + Number(r[c.key] || 0), 0)) : ''}
                    </td>
                  ))}
                  {showActionsCol && <td />}
                </tr>
              </tfoot>
            )}
          </table>
        </div>

        <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-sm text-slate-600">
          <span>{count} record{count === 1 ? '' : 's'}</span>
          {count > PAGE_SIZE && (
            <div className="flex items-center gap-2">
              <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}><ChevronLeft className="size-4" /></Button>
              <span>Page {page} of {totalPages}</span>
              <Button size="sm" variant="secondary" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}><ChevronRight className="size-4" /></Button>
            </div>
          )}
        </div>
      </Card>

      <Modal
        open={!!editing}
        onClose={() => setEditing(null)}
        title={isNew ? `Add ${config.singular || 'record'}` : `Edit ${config.singular || 'record'}`}
        size={config.modalSize || 'md'}
        footer={
          <>
            <Button variant="secondary" onClick={() => setEditing(null)}>Cancel</Button>
            <Button type="submit" form="crud-form" loading={saving}>{isNew ? 'Create' : 'Save changes'}</Button>
          </>
        }
      >
        <form id="crud-form" onSubmit={save} className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {errors._form && <div className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700 sm:col-span-2">{errors._form}</div>}
          {visibleFields.map((f) =>
            f.type === 'checkbox' ? (
              <div key={f.name} className={f.colSpan === 1 ? '' : 'sm:col-span-2'}>{renderInput(f)}</div>
            ) : (
              <Field
                key={f.name}
                label={f.label}
                required={f.required && !(f.editOnlyOptional && !isNew)}
                error={errors[f.name]}
                hint={typeof f.hint === 'function' ? f.hint(isNew) : f.hint}
                className={f.colSpan === 1 ? '' : 'sm:col-span-2'}
              >
                {renderInput(f)}
              </Field>
            ),
          )}
        </form>
      </Modal>

      <ConfirmDialog
        open={!!confirm}
        title={confirm?.title}
        message={confirm?.message}
        confirmLabel={confirm?.label}
        onCancel={() => setConfirm(null)}
        onConfirm={() => confirm?.run()}
        loading={busy}
      />
    </>
  )
}

export function fmtNum(n) {
  return Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 })
}

export const activeBadge = (row) =>
  row.is_active ? <Badge tone="green">Active</Badge> : <Badge tone="gray">Inactive</Badge>
