import { useEffect, useMemo, useState } from 'react'
import { CalendarDays, ChevronLeft, ChevronRight, Clock, MapPin } from 'lucide-react'
import api from '../api/client'
import { Card, Spinner, cx } from './ui'

/** Colour per item type. */
export const TYPE_STYLE = {
  exam: { label: 'Exam', dot: 'bg-rose-500', chip: 'bg-rose-50 text-rose-700 ring-rose-200' },
  holiday: { label: 'Holiday', dot: 'bg-emerald-500', chip: 'bg-emerald-50 text-emerald-700 ring-emerald-200' },
  event: { label: 'Event', dot: 'bg-teal-600', chip: 'bg-teal-50 text-teal-800 ring-teal-200' },
  meeting: { label: 'Meeting / PTM', dot: 'bg-sky-500', chip: 'bg-sky-50 text-sky-700 ring-sky-200' },
  sports: { label: 'Sports', dot: 'bg-orange-500', chip: 'bg-orange-50 text-orange-700 ring-orange-200' },
  cultural: { label: 'Cultural', dot: 'bg-violet-500', chip: 'bg-violet-50 text-violet-700 ring-violet-200' },
  deadline: { label: 'Deadline / result', dot: 'bg-amber-500', chip: 'bg-amber-50 text-amber-800 ring-amber-200' },
  activity: { label: 'Activity', dot: 'bg-indigo-500', chip: 'bg-indigo-50 text-indigo-700 ring-indigo-200' },
  other: { label: 'Other', dot: 'bg-slate-400', chip: 'bg-slate-100 text-slate-700 ring-slate-200' },
}
const style = (t) => TYPE_STYLE[t] || TYPE_STYLE.other

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)
const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

function useFeed(start, end) {
  const [state, setState] = useState({ loading: true, items: [] })
  useEffect(() => {
    let alive = true
    setState((s) => ({ ...s, loading: true }))
    api.get('/campus/calendar/', { params: { start, end } })
      .then((r) => alive && setState({ loading: false, items: r.data.items }))
      .catch(() => alive && setState({ loading: false, items: [] }))
    return () => { alive = false }
  }, [start, end])
  return state
}

function ItemRow({ item }) {
  const s = style(item.type)
  const multi = item.start !== item.end
  return (
    <li className="flex gap-3 py-2.5">
      <span className={cx('mt-1.5 size-2.5 shrink-0 rounded-full', s.dot)} />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium text-slate-800">{item.title}</p>
        <p className="mt-0.5 flex flex-wrap gap-x-3 gap-y-0.5 text-xs text-slate-500">
          <span>{s.label}{item.meta ? ` · ${item.meta}` : ''}</span>
          {multi && <span>{fmt(item.start)} – {fmt(item.end)}</span>}
          {item.time && <span className="inline-flex items-center gap-1"><Clock className="size-3" />{item.time}</span>}
          {item.location && <span className="inline-flex items-center gap-1"><MapPin className="size-3" />{item.location}</span>}
        </p>
      </div>
    </li>
  )
}
const fmt = (s) => new Date(s + 'T00:00:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })

/**
 * Month calendar of events, exams, holidays (and staff-only meetings/activities).
 * compact: smaller cells for the dashboard.
 */
export default function AcademicCalendar({ compact = false }) {
  const now = new Date()
  const [month, setMonth] = useState(new Date(now.getFullYear(), now.getMonth(), 1))
  const [selected, setSelected] = useState(iso(now))
  const [hidden, setHidden] = useState(new Set())

  const gridStart = addDays(month, -month.getDay())
  const gridEnd = addDays(gridStart, 41)
  const { loading, items } = useFeed(iso(gridStart), iso(gridEnd))

  const visible = useMemo(() => items.filter((i) => !hidden.has(i.type)), [items, hidden])
  const byDay = useMemo(() => {
    const map = {}
    for (const it of visible) {
      for (let d = new Date(it.start + 'T00:00:00'); iso(d) <= it.end; d = addDays(d, 1)) {
        ;(map[iso(d)] ||= []).push(it)
      }
    }
    return map
  }, [visible])
  const typesPresent = useMemo(() => [...new Set(items.map((i) => i.type))], [items])

  const days = Array.from({ length: 42 }, (_, i) => addDays(gridStart, i))
  const todayIso = iso(now)
  const dayItems = byDay[selected] || []
  const maxChips = compact ? 2 : 3

  const toggle = (t) => setHidden((h) => { const n = new Set(h); n.has(t) ? n.delete(t) : n.add(t); return n })
  const go = (delta) => setMonth((m) => new Date(m.getFullYear(), m.getMonth() + delta, 1))

  return (
    <div className="grid gap-4 xl:grid-cols-[1fr_20rem]">
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 border-b border-slate-200 px-4 py-3">
          <CalendarDays className="size-5 text-brand-600" />
          <h2 className="text-base font-semibold text-slate-900">
            {month.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })}
          </h2>
          {loading && <Spinner className="size-4" />}
          <div className="ml-auto flex items-center gap-1">
            <button onClick={() => { setMonth(new Date(now.getFullYear(), now.getMonth(), 1)); setSelected(todayIso) }}
              className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50">Today</button>
            <button onClick={() => go(-1)} className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100" aria-label="Previous month"><ChevronLeft className="size-4" /></button>
            <button onClick={() => go(1)} className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100" aria-label="Next month"><ChevronRight className="size-4" /></button>
          </div>
        </div>

        <div className="grid grid-cols-7 border-b border-slate-200 bg-slate-50 text-center text-[11px] font-semibold uppercase tracking-wide text-slate-500">
          {WEEKDAYS.map((w, i) => <div key={w} className={cx('py-2', (i === 5 || i === 6) && 'text-slate-400')}>{w}</div>)}
        </div>
        <div className="grid grid-cols-7">
          {days.map((d) => {
            const key = iso(d)
            const list = byDay[key] || []
            const inMonth = d.getMonth() === month.getMonth()
            const weekend = d.getDay() === 5 || d.getDay() === 6
            const isHoliday = list.some((i) => i.type === 'holiday')
            return (
              <button
                key={key}
                onClick={() => setSelected(key)}
                className={cx(
                  'group relative border-b border-r border-slate-100 p-1.5 text-left align-top transition hover:bg-brand-50/50',
                  compact ? 'min-h-[4.25rem]' : 'min-h-[6.5rem]',
                  !inMonth && 'bg-slate-50/60 text-slate-400',
                  weekend && inMonth && 'bg-slate-50/40',
                  isHoliday && inMonth && 'bg-emerald-50/40',
                  selected === key && 'ring-2 ring-inset ring-brand-500',
                )}
              >
                <span className={cx(
                  'inline-grid size-6 place-items-center rounded-full text-xs',
                  key === todayIso ? 'bg-brand-600 font-semibold text-white' : inMonth ? 'text-slate-700' : 'text-slate-400',
                )}>{d.getDate()}</span>
                <div className="mt-0.5 space-y-0.5">
                  {list.slice(0, maxChips).map((it) => (
                    <div key={it.id} className={cx('truncate rounded px-1 py-px text-[10.5px] font-medium ring-1 ring-inset', style(it.type).chip)} title={it.title}>
                      {compact ? '' : it.time ? `${it.time} ` : ''}{it.title}
                    </div>
                  ))}
                  {list.length > maxChips && <div className="px-1 text-[10.5px] font-medium text-slate-500">+{list.length - maxChips} more</div>}
                </div>
              </button>
            )
          })}
        </div>

        {typesPresent.length > 0 && (
          <div className="flex flex-wrap gap-2 border-t border-slate-200 px-4 py-3">
            {typesPresent.map((t) => (
              <button key={t} onClick={() => toggle(t)}
                className={cx('inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset transition',
                  hidden.has(t) ? 'bg-white text-slate-400 ring-slate-200 line-through' : style(t).chip)}>
                <span className={cx('size-2 rounded-full', style(t).dot)} />{style(t).label}
              </button>
            ))}
          </div>
        )}
      </Card>

      <div className="space-y-4">
        <Card className="p-4">
          <h3 className="text-sm font-semibold text-slate-900">
            {new Date(selected + 'T00:00:00').toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' })}
          </h3>
          {dayItems.length ? (
            <ul className="divide-y divide-slate-100">{dayItems.map((it) => <ItemRow key={it.id} item={it} />)}</ul>
          ) : (
            <p className="py-6 text-center text-sm text-slate-400">Nothing scheduled.</p>
          )}
        </Card>
        <Upcoming />
      </div>
    </div>
  )
}

function Upcoming() {
  const start = iso(new Date())
  const end = iso(addDays(new Date(), 30))
  const { loading, items } = useFeed(start, end)
  const list = items.filter((i) => i.end >= start).slice(0, 8)
  return (
    <Card className="p-4">
      <h3 className="text-sm font-semibold text-slate-900">Next 30 days</h3>
      {loading ? (
        <div className="flex justify-center py-6"><Spinner className="size-5" /></div>
      ) : list.length ? (
        <ul className="divide-y divide-slate-100">
          {list.map((it) => (
            <li key={it.id} className="flex gap-3 py-2.5">
              <div className="w-11 shrink-0 rounded-md bg-slate-100 py-1 text-center">
                <p className="text-[10px] font-semibold uppercase text-slate-500">{new Date(it.start + 'T00:00:00').toLocaleDateString('en-GB', { month: 'short' })}</p>
                <p className="text-sm font-semibold leading-tight text-slate-800">{new Date(it.start + 'T00:00:00').getDate()}</p>
              </div>
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-slate-800">{it.title}</p>
                <p className="flex items-center gap-1.5 text-xs text-slate-500">
                  <span className={cx('size-2 rounded-full', style(it.type).dot)} />{style(it.type).label}{it.meta ? ` · ${it.meta}` : ''}
                </p>
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <p className="py-6 text-center text-sm text-slate-400">Nothing coming up.</p>
      )}
    </Card>
  )
}
