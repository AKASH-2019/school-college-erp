import CrudPage, { activeBadge } from '../../components/CrudPage'
import { Badge } from '../../components/ui'

const USER_TYPES = [
  { value: 'staff', label: 'Staff' },
  { value: 'student', label: 'Student' },
  { value: 'parent', label: 'Parent' },
]
const typeTone = { staff: 'violet', student: 'blue', parent: 'amber' }

export default function UsersPage({ create = false }) {
  return (
    <CrudPage
      autoOpenCreate={create}
      config={{
        title: 'Users',
        singular: 'user',
        subtitle: 'Staff, student and parent logins. Staff access is controlled by their role.',
        breadcrumb: 'Master Settings',
        menuCode: 'master-settings.user-list',
        createMenuCode: 'master-settings.create-user',
        endpoint: '/users/',
        lookups: ['roles'],
        modalSize: 'lg',
        defaults: { user_type: 'staff', is_active: true },
        itemLabel: (r) => r.username,
        filters: [
          { name: 'user_type', label: 'Type', options: USER_TYPES },
          { name: 'role', label: 'Role', lookup: 'roles' },
        ],
        columns: [
          {
            key: 'username',
            label: 'User',
            render: (r) => (
              <div>
                <p className="font-medium text-slate-800">{r.full_name}</p>
                <p className="text-xs text-slate-500">@{r.username}</p>
              </div>
            ),
          },
          { key: 'user_type', label: 'Type', render: (r) => <Badge tone={typeTone[r.user_type]}>{r.user_type}</Badge> },
          { key: 'role_name', label: 'Role' },
          { key: 'email', label: 'Email' },
          { key: 'phone', label: 'Phone' },
          { key: 'is_active', label: 'Status', render: activeBadge },
        ],
        fields: [
          { name: 'first_name', label: 'First name', colSpan: 1 },
          { name: 'last_name', label: 'Last name', colSpan: 1 },
          { name: 'username', label: 'Username', required: true, colSpan: 1 },
          {
            name: 'password',
            label: 'Password',
            type: 'password',
            required: true,
            editOnlyOptional: true,
            colSpan: 1,
            hint: (isNew) => (isNew ? 'At least 6 characters' : 'Leave blank to keep the current password'),
          },
          { name: 'email', label: 'Email', type: 'email', colSpan: 1 },
          { name: 'phone', label: 'Phone', colSpan: 1 },
          { name: 'user_type', label: 'User type', type: 'select', options: USER_TYPES, required: true, colSpan: 1 },
          {
            name: 'role',
            label: 'Role',
            type: 'select',
            lookup: 'roles',
            required: true,
            colSpan: 1,
            showIf: (f) => f.user_type === 'staff',
          },
          { name: 'is_active', label: 'Active (can sign in)', type: 'checkbox' },
        ],
      }}
    />
  )
}
