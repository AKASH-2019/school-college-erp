import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, GraduationCap, Layers, School, Users } from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../auth/AuthContext'
import MenuIcon from '../components/MenuIcon'
import AcademicCalendar from '../components/AcademicCalendar'
import { Card, PageHeader } from '../components/ui'

function firstLeaf(node) {
  if (!node.children?.length) return node
  for (const c of node.children) {
    const l = firstLeaf(c)
    if (l) return l
  }
  return null
}
function countLeaves(node) {
  return node.children?.length ? node.children.reduce((s, c) => s + countLeaves(c), 0) : 1
}

function Stat({ icon: Icon, label, value, to }) {
  const body = (
    <Card className="flex items-center gap-4 p-5 transition hover:border-brand-200 hover:shadow">
      <div className="grid size-11 place-items-center rounded-lg bg-brand-50 text-brand-700"><Icon className="size-5" /></div>
      <div>
        <p className="text-2xl font-semibold text-slate-900">{value ?? '—'}</p>
        <p className="text-sm text-slate-500">{label}</p>
      </div>
    </Card>
  )
  return to ? <Link to={to}>{body}</Link> : body
}

function StaffDashboard() {
  const { user, menus, flatMenus, can } = useAuth()
  const [lk, setLk] = useState(null)

  useEffect(() => {
    api.get('/options/', { params: { include: 'sessions,classes,sections,students,employees' } })
      .then((r) => setLk(r.data)).catch(() => {})
  }, [])

  const current = lk?.sessions?.find((s) => s.is_current)
  const modules = menus.filter((m) => m.children?.length)
  const pathOf = (code) => (can(code) ? flatMenus.find((m) => m.code === code)?.path : null)

  return (
    <>
      <PageHeader
        title={`Welcome back, ${user.first_name || user.username}`}
        subtitle={current ? `Current session: ${current.name}` : 'No current academic session set yet.'}
      />

      <div className="mb-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat icon={GraduationCap} label="Active students" value={lk?.students?.length} to={pathOf('student-management.student-list')} />
        <Stat icon={Users} label="Active staff" value={lk?.employees?.length} to={pathOf('hr-and-attendance.employee.employee-list')} />
        <Stat icon={School} label="Classes" value={lk?.classes?.length} to={pathOf('basic-settings.class-list')} />
        <Stat icon={Layers} label="Sections" value={lk?.sections?.length} to={pathOf('basic-settings.section-list')} />
      </div>

      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500">Academic calendar</h2>
      <div className="mb-8"><AcademicCalendar compact /></div>

      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500">Your modules</h2>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {modules.map((m) => {
          const leaf = firstLeaf(m)
          return (
            <Link key={m.code} to={leaf?.path || '/'} className="group">
              <Card className="flex h-full items-center gap-3 p-4 transition group-hover:border-brand-300 group-hover:bg-brand-50/40">
                <div className="grid size-10 shrink-0 place-items-center rounded-lg bg-ink-900 text-white"><MenuIcon name={m.icon} className="size-5" /></div>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium text-slate-800">{m.name}</p>
                  <p className="text-xs text-slate-500">{countLeaves(m)} screens</p>
                </div>
                <ArrowRight className="size-4 text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-brand-600" />
              </Card>
            </Link>
          )
        })}
      </div>
    </>
  )
}

function PortalDashboard() {
  const { user, menus } = useAuth()
  const tiles = menus.filter((m) => m.path !== '/')
  return (
    <>
      <PageHeader
        title={`Hello, ${user.first_name || user.username}`}
        subtitle={user.user_type === 'parent' ? "Follow your children's progress, attendance and fees." : 'Your attendance, results and school updates in one place.'}
      />
      <div className="mb-8"><AcademicCalendar compact /></div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {tiles.map((m) => (
          <Link key={m.code} to={m.path} className="group">
            <Card className="flex items-center gap-3 p-5 transition group-hover:border-brand-300">
              <div className="grid size-11 place-items-center rounded-lg bg-brand-50 text-brand-700"><MenuIcon name={m.icon} className="size-5" /></div>
              <p className="flex-1 font-medium text-slate-800">{m.name}</p>
              <ArrowRight className="size-4 text-slate-300 group-hover:text-brand-600" />
            </Card>
          </Link>
        ))}
      </div>
    </>
  )
}

export default function DashboardPage() {
  const { user } = useAuth()
  return user.user_type === 'staff' ? <StaffDashboard /> : <PortalDashboard />
}
