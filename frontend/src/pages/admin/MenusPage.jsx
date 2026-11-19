import { useEffect, useState } from 'react'
import api from '../../api/client'
import CrudPage, { activeBadge } from '../../components/CrudPage'
import { Badge } from '../../components/ui'

const AUDIENCES = [
  { value: 'staff', label: 'Staff' },
  { value: 'student', label: 'Student' },
  { value: 'parent', label: 'Parent' },
]

export default function MenusPage() {
  const [parents, setParents] = useState([])

  useEffect(() => {
    api.get('/menus/', { params: { audience: 'staff' } }).then(({ data }) => {
      const byId = Object.fromEntries(data.map((m) => [m.id, m]))
      const label = (m) => (m.parent ? `${label(byId[m.parent])} › ${m.name}` : m.name)
      // groups only: a menu becomes a group when something is placed under it
      const hasKids = new Set(data.map((m) => m.parent).filter(Boolean))
      setParents(
        data
          .filter((m) => hasKids.has(m.id) || !m.parent)
          .map((m) => ({ value: m.id, label: label(m) }))
          .sort((a, b) => a.label.localeCompare(b.label)),
      )
    })
  }, [])

  return (
    <CrudPage
      config={{
        title: 'Menus',
        singular: 'menu',
        subtitle: 'Sidebar entries for staff, student and parent portals.',
        breadcrumb: 'Master Settings',
        menuCode: 'master-settings.menu-create',
        endpoint: '/menus/',
        modalSize: 'lg',
        defaults: { audience: 'staff', is_active: true, is_implemented: false, order: 0 },
        filters: [
          { name: 'audience', label: 'Audience', options: AUDIENCES },
          { name: 'parent', label: 'Under', options: parents },
        ],
        columns: [
          { key: 'name', label: 'Menu', render: (r) => <span className="font-medium text-slate-800">{r.name}</span> },
          { key: 'parent_name', label: 'Parent' },
          { key: 'code', label: 'Code', render: (r) => <code className="text-xs text-slate-500">{r.code}</code> },
          { key: 'path', label: 'Route', render: (r) => r.path || <span className="text-slate-400">group</span> },
          { key: 'audience', label: 'Audience', render: (r) => <Badge tone="blue">{r.audience}</Badge> },
          { key: 'is_active', label: 'Status', render: activeBadge },
        ],
        fields: [
          { name: 'name', label: 'Menu name', required: true, colSpan: 1 },
          { name: 'code', label: 'Code', required: true, colSpan: 1, hint: 'Unique, e.g. student-management.student-list' },
          { name: 'parent', label: 'Parent menu', type: 'select', options: parents, hint: 'Leave empty for a top-level module' },
          { name: 'path', label: 'Frontend route', colSpan: 1, hint: 'Empty for groups' },
          { name: 'icon', label: 'Icon', colSpan: 1, hint: 'lucide icon name, top level only' },
          { name: 'order', label: 'Order', type: 'number', nullable: false, colSpan: 1 },
          { name: 'audience', label: 'Audience', type: 'select', options: AUDIENCES, required: true, colSpan: 1 },
          { name: 'is_active', label: 'Active', type: 'checkbox', colSpan: 1 },
          { name: 'is_implemented', label: 'Screen is built (otherwise shows "coming soon")', type: 'checkbox', colSpan: 1 },
        ],
      }}
    />
  )
}
