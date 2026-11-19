import { choices, col, daysAgo, fld, flt, screen, sectionOfClass, statusBadge, today } from './helpers'

const SM = 'student-management.'
const SA = 'student-attendance.'

const GENDER = choices([['male', 'Male'], ['female', 'Female'], ['other', 'Other']])
const STATUS = choices([['active', 'Active'], ['archived', 'Archived'], ['passed_out', 'Passed out'], ['deleted', 'Deleted']])
const RELIGION = choices([['Islam', 'Islam'], ['Hinduism', 'Hinduism'], ['Buddhism', 'Buddhism'], ['Christianity', 'Christianity'], ['Other', 'Other']])
const ATT = choices([['present', 'Present'], ['late', 'Late'], ['absent', 'Absent'], ['leave', 'On leave']])
const LEAVE = choices([['pending', 'Pending'], ['approved', 'Approved'], ['rejected', 'Rejected']])
const DOCS = choices([['birth_certificate', 'Birth certificate'], ['parent_nid', 'Parent ID'], ['transfer_certificate', 'Transfer certificate'], ['medical', 'Medical record'], ['other', 'Other']])

const fullName = (r) => `${r.first_name} ${r.last_name || ''}`.trim()
const nameCol = col.two('first_name', 'Student', fullName, (r) => `Adm ${r.admission_no}${r.roll_no ? ` · Roll ${r.roll_no}` : ''}`)
const classCol = { key: 'school_class', label: 'Class', nowrap: true, render: (r) => r.section_label || r.school_class_label || '—' }

/* ---------------- students ---------------- */
const studentFields = [
  fld.req('admission_no', 'Admission no.', { colSpan: 1 }),
  fld.text('roll_no', 'Roll no.', { colSpan: 1 }),
  fld.req('first_name', 'First name', { colSpan: 1 }),
  fld.text('last_name', 'Last name', { colSpan: 1 }),
  fld.opts('gender', 'Gender', GENDER, { required: true, colSpan: 1 }),
  fld.date('date_of_birth', 'Date of birth', { colSpan: 1 }),
  fld.text('blood_group', 'Blood group', { colSpan: 1 }),
  fld.opts('religion', 'Religion', RELIGION, { colSpan: 1 }),
  fld.text('nationality', 'Nationality', { colSpan: 1 }),
  fld.date('admission_date', 'Admission date', { colSpan: 1 }),
  fld.sel('session', 'Session', 'sessions', { required: true, colSpan: 1 }),
  fld.sel('school_class', 'Class', 'classes', { required: true, colSpan: 1 }),
  fld.sel('section', 'Section', 'sections', { colSpan: 1, optionFilter: sectionOfClass() }),
  fld.sel('shift', 'Shift', 'shifts', { colSpan: 1, optionFilter: (o) => o.kind === 'class' }),
  fld.text('father_name', "Father's name", { colSpan: 1 }),
  fld.text('father_profession', "Father's profession", { colSpan: 1 }),
  fld.text('father_phone', "Father's phone", { colSpan: 1 }),
  fld.text('mother_name', "Mother's name", { colSpan: 1 }),
  fld.text('mother_profession', "Mother's profession", { colSpan: 1 }),
  fld.text('mother_phone', "Mother's phone", { colSpan: 1 }),
  fld.text('guardian_name', 'Guardian name', { colSpan: 1 }),
  fld.text('guardian_relation', 'Relation', { colSpan: 1 }),
  fld.text('guardian_phone', 'Guardian phone', { colSpan: 1 }),
  fld.text('guardian_email', 'Guardian email', { type: 'email', colSpan: 1 }),
  fld.area('present_address', 'Present address'),
  fld.text('previous_school', 'Previous school', { colSpan: 1 }),
  fld.text('sibling_group', 'Sibling group', { colSpan: 1, hint: 'Same code for siblings, e.g. elder sibling’s admission no.' }),
  fld.text('transport_route', 'Transport route', { colSpan: 1 }),
  fld.text('vehicle_no', 'Vehicle no.', { colSpan: 1 }),
  fld.text('pickup_point', 'Pickup point', { colSpan: 1 }),
  fld.opts('status', 'Status', STATUS, { colSpan: 1 }),
  fld.area('remarks', 'Remarks'),
]

const students = {
  singular: 'student',
  endpoint: '/students/students/',
  modalSize: 'lg',
  fixedParams: { status: 'active' },
  defaults: () => ({ status: 'active', nationality: 'Bangladeshi', admission_date: today() }),
  itemLabel: (r) => `${fullName(r)} (${r.admission_no})`,
  columns: [nameCol, classCol, col.choice('gender', 'Gender'), col.two('guardian_name', 'Guardian', (r) => r.guardian_name || r.father_name || '—', (r) => r.guardian_phone || r.father_phone || ''), col.label('session', 'Session'), col.status()],
  fields: studentFields,
  filters: [
    flt.sel('session', 'Session', 'sessions'), flt.sel('school_class', 'Class', 'classes'), flt.sel('section', 'Section', 'sections'),
    flt.opts('gender', 'Gender', GENDER), flt.opts('religion', 'Religion', RELIGION),
  ],
  rowActions: [{ name: 'archive', label: 'Archive', tone: 'amber', show: (r) => r.status === 'active', confirm: 'Move this student to the archive?' }],
}

const archived = screen(students, {
  title: 'Archived Students', fixedParams: { status: 'archived' }, defaults: () => ({ status: 'archived', nationality: 'Bangladeshi' }),
  rowActions: [{ name: 'restore', label: 'Restore', tone: 'green' }],
})

/* ---------------- credentials (user accounts) ---------------- */
const credentials = (userType, title) => ({
  title,
  singular: `${userType} login`,
  endpoint: '/users/',
  fixedParams: { user_type: userType },
  defaults: { user_type: userType, is_active: true },
  itemLabel: (r) => r.username,
  columns: [col.two('username', 'User', (r) => r.full_name, (r) => `@${r.username}`), col.text('email', 'Email'), col.text('phone', 'Phone'),
    col.date('last_login', 'Last login'), col.active()],
  fields: [
    fld.text('first_name', 'First name', { colSpan: 1 }), fld.text('last_name', 'Last name', { colSpan: 1 }),
    fld.req('username', 'Username', { colSpan: 1 }),
    { name: 'password', label: 'Password', type: 'password', required: true, editOnlyOptional: true, colSpan: 1, hint: (n) => (n ? 'At least 6 characters' : 'Leave blank to keep') },
    fld.text('email', 'Email', { type: 'email', colSpan: 1 }), fld.text('phone', 'Phone', { colSpan: 1 }),
    fld.check('is_active', 'Can sign in'),
  ],
})

/* ---------------- attendance ---------------- */
const attendance = {
  singular: 'attendance entry',
  endpoint: '/students/student-attendance/',
  defaults: () => ({ date: today(), status: 'present' }),
  itemLabel: (r) => `${r.student_label} on ${r.date}`,
  columns: [col.date('date'), col.label('student', 'Student'), col.time('in_time', 'In'), col.time('out_time', 'Out'), col.status(), col.text('remarks', 'Remarks')],
  fields: [
    fld.sel('student', 'Student', 'students', { required: true }),
    fld.date('date', 'Date', { required: true, colSpan: 1 }),
    fld.opts('status', 'Status', ATT, { required: true, colSpan: 1 }),
    fld.time('in_time', 'In time', { colSpan: 1 }), fld.time('out_time', 'Out time', { colSpan: 1 }),
    fld.text('remarks', 'Remarks'),
  ],
  filters: [flt.sel('student__school_class', 'Class', 'classes'), flt.sel('student__section', 'Section', 'sections'), flt.opts('status', 'Status', ATT),
    flt.from('date'), flt.to('date')],
}

const studentLeaves = {
  singular: 'leave request',
  endpoint: '/students/student-leaves/',
  defaults: () => ({ start_date: today(), end_date: today(), status: 'pending' }),
  columns: [col.label('student', 'Student'), col.date('start_date', 'From'), col.date('end_date', 'To'), col.text('reason', 'Reason'), col.status()],
  fields: [fld.sel('student', 'Student', 'students', { required: true }), fld.date('start_date', 'From', { required: true, colSpan: 1 }),
    fld.date('end_date', 'To', { required: true, colSpan: 1 }), fld.area('reason', 'Reason', { required: true }), fld.text('remarks', 'Remarks')],
  filters: [flt.opts('status', 'Status', LEAVE), flt.sel('student__school_class', 'Class', 'classes'), flt.from('start_date')],
  rowActions: [
    { name: 'approve', label: 'Approve', tone: 'green', show: (r) => r.status === 'pending' },
    { name: 'reject', label: 'Reject', tone: 'red', show: (r) => r.status === 'pending' },
  ],
}

/* ---------------- others ---------------- */
const worksheets = {
  singular: 'worksheet',
  endpoint: '/students/worksheets/',
  modalSize: 'lg',
  defaults: () => ({ assigned_on: today() }),
  itemLabel: (r) => r.title,
  columns: [col.text('title', 'Title'), col.label('school_class', 'Class'), col.label('section', 'Section'), col.label('subject', 'Subject'),
    col.label('teacher', 'Teacher'), col.date('assigned_on', 'Assigned'), col.date('due_date', 'Due')],
  fields: [fld.req('title', 'Title'), fld.sel('school_class', 'Class', 'classes', { required: true, colSpan: 1 }),
    fld.sel('section', 'Section', 'sections', { colSpan: 1, optionFilter: sectionOfClass() }),
    fld.sel('subject', 'Subject', 'subjects', { required: true, colSpan: 1 }), fld.sel('teacher', 'Teacher', 'teachers', { colSpan: 1 }),
    fld.date('assigned_on', 'Assigned on', { required: true, colSpan: 1 }), fld.date('due_date', 'Due date', { colSpan: 1 }), fld.area('description', 'Instructions')],
  filters: [flt.sel('school_class', 'Class', 'classes'), flt.sel('subject', 'Subject', 'subjects'), flt.sel('teacher', 'Teacher', 'teachers'), flt.from('assigned_on')],
}

const studentSubjects = {
  singular: 'subject assignment',
  endpoint: '/students/student-subjects/',
  columns: [col.label('student', 'Student'), col.label('subject', 'Subject'), col.label('session', 'Session'), col.bool('is_optional', '4th subject')],
  fields: [fld.sel('student', 'Student', 'students', { required: true }), fld.sel('subject', 'Subject', 'subjects', { required: true, colSpan: 1 }),
    fld.sel('session', 'Session', 'sessions', { required: true, colSpan: 1 }), fld.check('is_optional', 'Optional (4th) subject')],
  filters: [flt.sel('student__school_class', 'Class', 'classes'), flt.sel('subject', 'Subject', 'subjects'), flt.sel('session', 'Session', 'sessions')],
}

const pickup = {
  singular: 'pickup person',
  endpoint: '/students/pickup-people/',
  defaults: { is_active: true },
  columns: [col.label('student', 'Student'), col.text('name', 'Pickup person'), col.text('relation', 'Relation'), col.text('phone', 'Phone'), col.text('card_no', 'Card no.'), col.active()],
  fields: [fld.sel('student', 'Student', 'students', { required: true }), fld.req('name', 'Name', { colSpan: 1 }), fld.req('relation', 'Relation', { colSpan: 1 }),
    fld.req('phone', 'Phone', { colSpan: 1 }), fld.text('card_no', 'Card no.', { colSpan: 1 }), fld.check('is_active', 'Active')],
  filters: [flt.bool('is_active', 'Active')],
}

const transportCols = [nameCol, classCol, col.text('transport_route', 'Route'), col.text('vehicle_no', 'Vehicle'), col.text('pickup_point', 'Pickup point')]

export default {
  [SM + 'student-list']: screen(students, { title: 'Students', subtitle: 'All active students. Use filters to narrow by class or section.' }),
  [SM + 'student-details']: screen(students, { title: 'Student Details' }),
  [SM + 'student-edit']: screen(students, { title: 'Edit Students', noCreate: true }),
  [SM + 'add-archive-student']: screen(archived, { title: 'Add Archive Student', autoCreate: true }),
  [SM + 'archived-student-list']: archived,
  [SM + 'deleted-students']: screen(students, {
    title: 'Deleted Students', fixedParams: { status: 'deleted' }, noCreate: true,
    rowActions: [{ name: 'restore', label: 'Restore', tone: 'green' }],
  }),
  [SM + 'promote-student']: screen(students, {
    title: 'Promote Students', subtitle: 'Filter by class, then edit each student’s class, section and session.', noCreate: true, noDelete: true,
  }),
  [SM + 'add-student-repeat']: screen(students, { title: 'Repeat Students', subtitle: 'Keep a student in the same class for the new session by editing the session.', noCreate: true, noDelete: true }),
  [SM + 'session-summary']: screen(students, { title: 'Session Summary', readOnly: true, fixedParams: {}, filters: [flt.sel('session', 'Session', 'sessions'), flt.sel('school_class', 'Class', 'classes'), flt.opts('status', 'Status', STATUS)] }),
  [SM + 'historical-data']: screen(students, { title: 'Historical Data', readOnly: true, fixedParams: {}, filters: [flt.sel('session', 'Session', 'sessions'), flt.opts('status', 'Status', STATUS), flt.from('admission_date', 'Admitted from'), flt.to('admission_date', 'Admitted to')] }),
  [SM + 'generate-roll-no']: screen(students, { title: 'Roll Numbers', subtitle: 'Edit a student to set the roll number.', noCreate: true, noDelete: true, rowActions: [] }),
  [SM + 'sibling-assign']: screen(students, {
    title: 'Sibling Assign', subtitle: 'Give siblings the same sibling-group code.', noCreate: true, noDelete: true, rowActions: [],
    columns: [nameCol, classCol, col.text('father_name', 'Father'), col.text('sibling_group', 'Sibling group')],
  }),
  [SM + 'sibling-report']: screen(students, {
    title: 'Sibling Report', readOnly: true, fixedParams: { status: 'active', has_siblings: 'true' }, ordering: 'sibling_group',
    columns: [col.text('sibling_group', 'Group'), nameCol, classCol, col.text('father_name', 'Father'), col.text('father_phone', 'Phone')],
  }),
  [SM + 'vehicle-info-update']: screen(students, {
    title: 'Transport & Vehicle Info', noCreate: true, noDelete: true, rowActions: [], columns: transportCols,
    filters: [flt.bool('has_transport', 'Uses transport'), flt.sel('school_class', 'Class', 'classes')], initialFilters: { has_transport: 'true' },
  }),
  [SM + 'profession-report']: screen(students, {
    title: 'Guardian Profession Report', readOnly: true,
    columns: [nameCol, classCol, col.text('father_name', 'Father'), col.text('father_profession', 'Father’s profession'), col.text('mother_profession', 'Mother’s profession')],
    filters: [{ name: 'father_profession__icontains', label: 'Profession', options: choices(['Businessman', 'Doctor', 'Engineer', 'Teacher', 'Banker', 'Govt. service', 'Lawyer', 'Farmer', 'Private service', 'Expatriate'].map((p) => [p, p])) }, flt.sel('school_class', 'Class', 'classes')],
  }),
  [SM + 'gender-report']: screen(students, { title: 'Gender Report', readOnly: true, initialFilters: { gender: 'female' } }),
  [SM + 'foreign-student-report']: screen(students, {
    title: 'Foreign Students', readOnly: true, fixedParams: { status: 'active', foreign: 'true' },
    columns: [nameCol, classCol, col.text('nationality', 'Nationality'), col.text('guardian_phone', 'Guardian phone')],
  }),
  'master-settings.parent-student-user-list': screen(credentials('student', 'Parent & Student Users'), {
    fixedParams: {}, initialFilters: { user_type: 'student' }, noCreate: true,
    columns: [col.two('username', 'User', (r) => r.full_name, (r) => `@${r.username}`), { key: 'user_type', label: 'Type', render: (r) => statusBadge({ ...r, status: r.user_type, status_display: r.user_type }) },
      col.text('email', 'Email'), col.text('phone', 'Phone'), col.date('last_login', 'Last login'), col.active()],
    filters: [flt.opts('user_type', 'Type', choices([['student', 'Student'], ['parent', 'Parent']])), flt.bool('is_active', 'Active')],
  }),
  [SM + 'parents-credentials']: credentials('parent', 'Parent Logins'),
  [SM + 'students-credentials']: credentials('student', 'Student Logins'),
  [SM + 'parent-document']: {
    title: 'Student & Parent Documents', singular: 'document', endpoint: '/students/student-documents/',
    defaults: () => ({ received_on: today(), doc_type: 'birth_certificate' }),
    columns: [col.label('student', 'Student'), col.choice('doc_type', 'Type'), col.text('title', 'Title'), col.text('reference_no', 'Reference'), col.date('received_on', 'Received')],
    fields: [fld.sel('student', 'Student', 'students', { required: true }), fld.opts('doc_type', 'Type', DOCS, { required: true, colSpan: 1 }),
      fld.req('title', 'Title', { colSpan: 1 }), fld.text('reference_no', 'Reference no.', { colSpan: 1 }), fld.date('received_on', 'Received on', { colSpan: 1 }), fld.text('remarks', 'Remarks')],
    filters: [flt.opts('doc_type', 'Type', DOCS)],
  },
  [SM + 'pickup-card']: screen(pickup, { title: 'Pickup Cards' }),
  [SM + 'pickup-id-card-print']: screen(pickup, { title: 'Pickup / ID Card Print', readOnly: true, subtitle: 'Export the list to print cards.' }),
  [SM + 'create-worksheet']: screen(worksheets, { title: 'Create Worksheet', autoCreate: true }),
  [SM + 'worksheet-list']: screen(worksheets, { title: 'Worksheets' }),
  [SM + 'form-download-list']: {
    title: 'Downloadable Forms', singular: 'form', endpoint: '/students/download-forms/', defaults: { is_active: true },
    columns: [col.text('title', 'Form'), col.text('category', 'Category'),
      { key: 'link', label: 'Link', render: (r) => (r.link ? <a href={r.link} target="_blank" rel="noreferrer" className="text-brand-700 hover:underline">Open</a> : '—') }, col.active()],
    fields: [fld.req('title', 'Title', { colSpan: 1 }), fld.text('category', 'Category', { colSpan: 1 }), fld.text('link', 'Link (URL)', { type: 'url' }), fld.text('description', 'Description'), fld.check('is_active', 'Active')],
  },
  [SM + 'school-timing']: null, // filled from hr.jsx (class shifts)
  [SM + 'students-subject-report']: screen(studentSubjects, { title: 'Students’ Subject Report', readOnly: true }),
  'basic-settings.students-subject-assign': screen(studentSubjects, { title: 'Students’ Subject Assign' }),

  [SA + 'daily-student-attendance']: screen(attendance, { title: 'Daily Student Attendance', initialFilters: () => ({ date__gte: today(), date__lte: today() }) }),
  [SA + 'manual-attendance']: screen(attendance, { title: 'Manual Attendance Entry', autoCreate: true, initialFilters: () => ({ date__gte: today() }) }),
  [SA + 'attendance-dashboard']: screen(attendance, { title: 'Attendance Dashboard', readOnly: true, initialFilters: () => ({ date__gte: today(), status: 'absent' }) }),
  [SA + 'student-time-card']: screen(attendance, { title: 'Student Time Card', readOnly: true, filters: [flt.sel('student', 'Student', 'students'), flt.from('date'), flt.to('date')] }),
  [SA + 'students-monthly-report']: screen(attendance, { title: 'Monthly Attendance Report', readOnly: true, initialFilters: () => ({ date__gte: daysAgo(30) }) }),
  [SA + 'attendance-summary-report']: screen(attendance, { title: 'Attendance Summary', readOnly: true }),
  [SA + 'late-notification']: screen(attendance, { title: 'Late Arrivals', readOnly: true, fixedParams: { status: 'late' }, initialFilters: () => ({ date__gte: daysAgo(7) }) }),
  [SA + 'absent-sms']: screen(attendance, {
    title: 'Absent Students', subtitle: 'Today’s absentees. Export to send SMS to guardians.', readOnly: true, fixedParams: { status: 'absent' },
    initialFilters: () => ({ date__gte: today() }),
  }),
  [SA + 'student-leave-list']: screen(studentLeaves, { title: 'Student Leave' }),
  [SA + 'student-leave-approval']: screen(studentLeaves, { title: 'Student Leave Approval', noCreate: true, initialFilters: { status: 'pending' } }),
}

export { statusBadge }
