import CrudPage, { activeBadge } from '../../components/CrudPage'
import { Badge } from '../../components/ui'

const BC = 'Basic Settings'

export function SessionsPage() {
  return (
    <CrudPage
      config={{
        title: 'Academic Sessions',
        singular: 'session',
        subtitle: 'Academic years. Exactly one session is marked current.',
        breadcrumb: BC,
        menuCode: 'basic-settings.session-list',
        endpoint: '/academics/sessions/',
        defaults: { is_active: true, is_current: false },
        columns: [
          { key: 'name', label: 'Session' },
          { key: 'start_date', label: 'Starts' },
          { key: 'end_date', label: 'Ends' },
          { key: 'is_current', label: 'Current', render: (r) => (r.is_current ? <Badge tone="amber">Current</Badge> : '—') },
          { key: 'is_active', label: 'Status', render: activeBadge },
        ],
        fields: [
          { name: 'name', label: 'Session name', required: true, hint: 'e.g. 2026 or 2026-2027' },
          { name: 'start_date', label: 'Start date', type: 'date', required: true, colSpan: 1 },
          { name: 'end_date', label: 'End date', type: 'date', required: true, colSpan: 1 },
          { name: 'is_current', label: 'Mark as current session', type: 'checkbox' },
          { name: 'is_active', label: 'Active', type: 'checkbox' },
        ],
      }}
    />
  )
}

export function ClassesPage() {
  return (
    <CrudPage
      config={{
        title: 'Classes',
        singular: 'class',
        subtitle: 'Grades offered by the school, in promotion order.',
        breadcrumb: BC,
        menuCode: 'basic-settings.class-list',
        endpoint: '/academics/classes/',
        defaults: { is_active: true, numeric_order: '' },
        columns: [
          { key: 'name', label: 'Class' },
          { key: 'code', label: 'Code' },
          { key: 'numeric_order', label: 'Order' },
          { key: 'section_count', label: 'Sections' },
          { key: 'is_active', label: 'Status', render: activeBadge },
        ],
        fields: [
          { name: 'name', label: 'Class name', required: true, hint: 'e.g. Play Group, Class 1, Grade 10' },
          { name: 'code', label: 'Code', required: true, colSpan: 1 },
          { name: 'numeric_order', label: 'Order', type: 'number', nullable: false, colSpan: 1, hint: 'Used for sorting and promotion' },
          { name: 'is_active', label: 'Active', type: 'checkbox' },
        ],
      }}
    />
  )
}

export function SectionsPage() {
  return (
    <CrudPage
      config={{
        title: 'Sections',
        singular: 'section',
        subtitle: 'Sections within each class.',
        breadcrumb: BC,
        menuCode: 'basic-settings.section-list',
        endpoint: '/academics/sections/',
        lookups: ['classes'],
        defaults: { is_active: true },
        filters: [{ name: 'school_class', label: 'Class', lookup: 'classes' }],
        itemLabel: (r) => `${r.class_name} - ${r.name}`,
        columns: [
          { key: 'class_name', label: 'Class' },
          { key: 'name', label: 'Section' },
          { key: 'capacity', label: 'Capacity' },
          { key: 'room_no', label: 'Room' },
          { key: 'is_active', label: 'Status', render: activeBadge },
        ],
        fields: [
          { name: 'school_class', label: 'Class', type: 'select', lookup: 'classes', required: true },
          { name: 'name', label: 'Section name', required: true, colSpan: 1, hint: 'e.g. A, B, Rose' },
          { name: 'capacity', label: 'Capacity', type: 'number', colSpan: 1 },
          { name: 'room_no', label: 'Room no.' },
          { name: 'is_active', label: 'Active', type: 'checkbox' },
        ],
      }}
    />
  )
}

export function SubjectTypesPage() {
  return (
    <CrudPage
      config={{
        title: 'Subject Types',
        singular: 'subject type',
        subtitle: 'Compulsory, optional, elective and so on.',
        breadcrumb: BC,
        menuCode: 'basic-settings.subject-type',
        endpoint: '/academics/subject-types/',
        defaults: { is_active: true },
        columns: [
          { key: 'name', label: 'Type' },
          { key: 'description', label: 'Description' },
          { key: 'is_active', label: 'Status', render: activeBadge },
        ],
        fields: [
          { name: 'name', label: 'Name', required: true },
          { name: 'description', label: 'Description', type: 'textarea' },
          { name: 'is_active', label: 'Active', type: 'checkbox' },
        ],
      }}
    />
  )
}

export function SubjectsPage() {
  return (
    <CrudPage
      config={{
        title: 'Subjects',
        singular: 'subject',
        subtitle: 'Subjects and the classes that take them.',
        breadcrumb: BC,
        menuCode: 'basic-settings.subject',
        endpoint: '/academics/subjects/',
        lookups: ['classes', 'subject_types'],
        modalSize: 'lg',
        defaults: { is_active: true, full_marks: 100, pass_marks: 33, classes: [] },
        filters: [
          { name: 'subject_type', label: 'Type', lookup: 'subject_types' },
          { name: 'classes', label: 'Class', lookup: 'classes' },
        ],
        columns: [
          { key: 'name', label: 'Subject' },
          { key: 'code', label: 'Code' },
          { key: 'subject_type_name', label: 'Type', render: (r) => <Badge tone="blue">{r.subject_type_name}</Badge> },
          {
            key: 'class_names',
            label: 'Classes',
            render: (r) => (r.class_names.length ? <span className="text-slate-600">{r.class_names.join(', ')}</span> : '—'),
          },
          { key: 'marks', label: 'Full / Pass', render: (r) => `${r.full_marks} / ${r.pass_marks}` },
          { key: 'is_active', label: 'Status', render: activeBadge },
        ],
        fields: [
          { name: 'name', label: 'Subject name', required: true, colSpan: 1 },
          { name: 'code', label: 'Code', required: true, colSpan: 1 },
          { name: 'subject_type', label: 'Subject type', type: 'select', lookup: 'subject_types', required: true },
          { name: 'full_marks', label: 'Full marks', type: 'number', nullable: false, colSpan: 1 },
          { name: 'pass_marks', label: 'Pass marks', type: 'number', nullable: false, colSpan: 1 },
          { name: 'classes', label: 'Taught in classes', type: 'multiselect', lookup: 'classes' },
          { name: 'is_active', label: 'Active', type: 'checkbox' },
        ],
      }}
    />
  )
}
