import { Link } from 'react-router-dom'
import CrudPage, { activeBadge } from '../../components/CrudPage'
import { Badge } from '../../components/ui'
import { useAuth } from '../../auth/AuthContext'

export default function RolesPage() {
  const { can } = useAuth()
  return (
    <CrudPage
      config={{
        title: 'Roles',
        singular: 'role',
        subtitle: 'Staff roles. Set what each role can open on the Menu Permission screen.',
        breadcrumb: 'Master Settings',
        menuCode: 'master-settings.role-list',
        endpoint: '/roles/',
        defaults: { is_active: true },
        columns: [
          {
            key: 'name',
            label: 'Role',
            render: (r) => (
              <span className="font-medium text-slate-800">
                {r.name} {r.is_system && <Badge tone="violet">System</Badge>}
              </span>
            ),
          },
          { key: 'code', label: 'Code' },
          { key: 'description', label: 'Description' },
          { key: 'user_count', label: 'Users' },
          { key: 'is_active', label: 'Status', render: activeBadge },
          {
            key: 'perm',
            label: 'Permissions',
            render: (r) =>
              can('master-settings.menu-permission') ? (
                <Link to={`/permissions?role=${r.id}`} className="font-medium text-brand-700 hover:underline">
                  Manage →
                </Link>
              ) : '—',
          },
        ],
        fields: [
          { name: 'name', label: 'Role name', required: true, colSpan: 1 },
          { name: 'code', label: 'Code', required: true, colSpan: 1, hint: 'lowercase, e.g. class_teacher' },
          { name: 'description', label: 'Description', type: 'textarea' },
          { name: 'is_active', label: 'Active', type: 'checkbox' },
        ],
      }}
    />
  )
}
