import { Badge } from '../components/ui'
import { fmtNum } from '../components/CrudPage'

export const today = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
export const monthStart = () => today().slice(0, 8) + '01'
export const daysAgo = (n) => {
  const d = new Date(Date.now() - n * 864e5)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

/* ---------- formatting ---------- */
export const fmtDate = (s) => {
  if (!s) return '—'
  const d = new Date(s + (s.length === 10 ? 'T00:00:00' : ''))
  return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
}
export const fmtTime = (s) => (s ? s.slice(0, 5) : '—')
export const fmtMoney = (n) => (n === null || n === undefined || n === '' ? '—' : `৳ ${fmtNum(n)}`)

const TONES = {
  pending: 'amber', approved: 'green', rejected: 'gray', active: 'green', inactive: 'gray', released: 'gray',
  posted: 'green', draft: 'gray', cancelled: 'gray', issued: 'blue', returned: 'green', lost: 'gray',
  paid: 'green', due: 'amber', open: 'amber', in_progress: 'blue', resolved: 'green', requested: 'amber',
  completed: 'blue', new: 'blue', contacted: 'amber', visited: 'violet', applied: 'green', closed: 'gray',
  admitted: 'green', archived: 'gray', deleted: 'gray', passed_out: 'violet', checked: 'blue', final: 'green',
  sent: 'green', queued: 'amber', failed: 'gray', given: 'green', declined: 'gray', not_required: 'gray',
  present: 'green', absent: 'amber', late: 'violet', leave: 'blue', half_day: 'amber',
  low: 'gray', medium: 'amber', high: 'violet', closed_loan: 'gray',
}
export const statusBadge = (row, key = 'status') => {
  const v = row[key]
  if (v === null || v === undefined || v === '') return '—'
  return <Badge tone={TONES[v] || 'gray'}>{row[`${key}_display`] || v}</Badge>
}
export const yesNo = (v) => (v === true ? <Badge tone="green">Yes</Badge> : v === false ? <Badge tone="gray">No</Badge> : '—')

/* ---------- column helpers ---------- */
export const col = {
  text: (key, label, extra = {}) => ({ key, label, ...extra }),
  label: (key, label) => ({ key, label, render: (r) => r[`${key}_label`] ?? '—' }),
  date: (key, label = 'Date') => ({ key, label, nowrap: true, render: (r) => fmtDate(r[key]) }),
  time: (key, label) => ({ key, label, render: (r) => fmtTime(r[key]) }),
  money: (key, label = 'Amount', total = true) => ({ key, label, align: 'right', total, render: (r) => fmtMoney(r[key]) }),
  num: (key, label, total = false) => ({ key, label, align: 'right', total }),
  status: (key = 'status', label = 'Status') => ({ key, label, render: (r) => statusBadge(r, key) }),
  choice: (key, label) => ({ key, label, render: (r) => r[`${key}_display`] ?? r[key] ?? '—' }),
  bool: (key, label) => ({ key, label, render: (r) => yesNo(r[key]) }),
  active: () => ({ key: 'is_active', label: 'Status', render: (r) => (r.is_active ? <Badge tone="green">Active</Badge> : <Badge tone="gray">Inactive</Badge>) }),
  two: (key, label, top, bottom) => ({
    key, label,
    render: (r) => (
      <div>
        <p className="font-medium text-slate-800">{top(r)}</p>
        <p className="text-xs text-slate-500">{bottom(r)}</p>
      </div>
    ),
  }),
}

/* ---------- field helpers ---------- */
export const fld = {
  text: (name, label, extra = {}) => ({ name, label, ...extra }),
  req: (name, label, extra = {}) => ({ name, label, required: true, ...extra }),
  num: (name, label, extra = {}) => ({ name, label, type: 'number', ...extra }),
  date: (name, label, extra = {}) => ({ name, label, type: 'date', ...extra }),
  time: (name, label, extra = {}) => ({ name, label, type: 'time', ...extra }),
  area: (name, label, extra = {}) => ({ name, label, type: 'textarea', ...extra }),
  check: (name, label, extra = {}) => ({ name, label, type: 'checkbox', ...extra }),
  sel: (name, label, lookup, extra = {}) => ({ name, label, type: 'select', lookup, ...extra }),
  opts: (name, label, options, extra = {}) => ({ name, label, type: 'select', options, ...extra }),
}

/* ---------- filter helpers ---------- */
export const flt = {
  sel: (name, label, lookup) => ({ name, label, lookup }),
  opts: (name, label, options) => ({ name, label, options }),
  bool: (name, label) => ({ name, label, type: 'boolean' }),
  from: (field, label = 'From') => ({ name: `${field}__gte`, label, type: 'date' }),
  to: (field, label = 'To') => ({ name: `${field}__lte`, label, type: 'date' }),
}

/** Turn [['value','Label'], ...] into select options. */
export const choices = (pairs) => pairs.map(([value, label]) => ({ value, label }))

/** Sections filtered by the class chosen in the same form. */
export const sectionOfClass = (classField = 'school_class') => (o, form) =>
  !form[classField] || String(o.school_class_id) === String(form[classField])

/** Build a screen from a base resource config. */
export const screen = (base, over = {}) => ({ ...base, ...over })
