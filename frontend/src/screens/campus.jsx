import CalendarPage from '../pages/CalendarPage'
import { Badge } from '../components/ui'
import { choices, col, daysAgo, fld, flt, screen, sectionOfClass, today } from './helpers'

const GB = 'grade-book-report.'
const AM = 'activity-management.'
const EN = 'email-notification.'

/* ---------------- calendar events ---------------- */
export const EVENT_TYPES = choices([['event', 'School event'], ['exam', 'Exam'], ['holiday', 'Holiday'], ['meeting', 'Meeting / PTM'],
  ['sports', 'Sports'], ['cultural', 'Cultural'], ['deadline', 'Deadline'], ['other', 'Other']])
const AUDIENCE = choices([['all', 'Everyone'], ['staff', 'Staff only'], ['students', 'Students & parents']])

const events = {
  singular: 'event',
  endpoint: '/campus/events/',
  ordering: 'start_date',
  modalSize: 'lg',
  defaults: () => ({ event_type: 'event', audience: 'all', start_date: today(), end_date: today(), is_active: true }),
  itemLabel: (r) => r.title,
  columns: [col.text('title', 'Event', { render: (r) => <span className="font-medium text-slate-800">{r.title}</span> }),
    col.choice('event_type', 'Type'), col.date('start_date', 'From'), col.date('end_date', 'To'), col.time('start_time', 'Time'),
    col.text('location', 'Location'), col.choice('audience', 'For'), col.label('school_class', 'Class')],
  fields: [fld.req('title', 'Title'), fld.opts('event_type', 'Type', EVENT_TYPES, { required: true, colSpan: 1 }), fld.opts('audience', 'Audience', AUDIENCE, { colSpan: 1 }),
    fld.date('start_date', 'Start date', { required: true, colSpan: 1 }), fld.date('end_date', 'End date', { required: true, colSpan: 1 }),
    fld.time('start_time', 'Start time', { colSpan: 1 }), fld.time('end_time', 'End time', { colSpan: 1 }),
    fld.text('location', 'Location', { colSpan: 1 }), fld.sel('school_class', 'Only for class', 'classes', { colSpan: 1, hint: 'Leave empty for the whole school' }),
    fld.area('description', 'Description'), fld.check('is_active', 'Show on calendar')],
  filters: [flt.opts('event_type', 'Type', EVENT_TYPES), flt.opts('audience', 'Audience', AUDIENCE), flt.sel('school_class', 'Class', 'classes'), flt.from('start_date'), flt.to('start_date')],
}

/* ---------------- exams & marks ---------------- */
const TERMS = choices([['class_test', 'Class test'], ['first_term', 'First term'], ['mid_term', 'Mid term'], ['final', 'Final'], ['model_test', 'Model test']])
const exams = {
  title: 'Exams', singular: 'exam', endpoint: '/campus/exams/',
  defaults: { term: 'first_term', is_published: false },
  columns: [col.text('name', 'Exam'), col.choice('term', 'Term'), col.label('session', 'Session'), { key: 'school_class', label: 'Class', render: (r) => r.school_class_label || 'All classes' },
    col.date('start_date', 'Starts'), col.date('end_date', 'Ends'), col.date('result_date', 'Result'),
    { key: 'is_published', label: 'Result', render: (r) => (r.is_published ? <Badge tone="green">Published</Badge> : <Badge tone="gray">Not published</Badge>) }],
  fields: [fld.req('name', 'Exam name'), fld.opts('term', 'Term', TERMS, { colSpan: 1 }), fld.sel('session', 'Session', 'sessions', { required: true, colSpan: 1 }),
    fld.sel('school_class', 'Class', 'classes', { colSpan: 1, hint: 'Empty = all classes' }), fld.date('result_date', 'Result date', { colSpan: 1 }),
    fld.date('start_date', 'Start date', { required: true, colSpan: 1 }), fld.date('end_date', 'End date', { required: true, colSpan: 1 }), fld.text('remarks', 'Remarks')],
  filters: [flt.sel('session', 'Session', 'sessions'), flt.opts('term', 'Term', TERMS), flt.sel('school_class', 'Class', 'classes')],
  rowActions: [{ name: 'publish', label: 'Publish', tone: 'green', show: (r) => !r.is_published }, { name: 'unpublish', label: 'Unpublish', tone: 'amber', show: (r) => r.is_published }],
}

const MARK_STATUS = choices([['draft', 'Draft'], ['checked', 'Checked'], ['approved', 'Approved (HOK)'], ['final', 'Final (HOA)']])
const marks = {
  singular: 'mark',
  endpoint: '/campus/marks/',
  modalSize: 'lg',
  defaults: { full_marks: 100 },
  itemLabel: (r) => `${r.student_label} · ${r.subject_label}`,
  columns: [col.label('exam', 'Exam'), col.label('student', 'Student'), col.label('subject', 'Subject'),
    { key: 'marks_obtained', label: 'Marks', align: 'right', render: (r) => `${Number(r.marks_obtained)} / ${Number(r.full_marks)}` },
    { key: 'grade', label: 'Grade', render: (r) => <Badge tone={r.grade === 'F' ? 'amber' : r.grade?.startsWith('A') ? 'green' : 'blue'}>{r.grade || '—'}</Badge> },
    col.text('grade_point', 'GP'), col.status()],
  fields: [fld.sel('exam', 'Exam', 'exams', { required: true }), fld.sel('student', 'Student', 'students', { required: true, colSpan: 1 }),
    fld.sel('subject', 'Subject', 'subjects', { required: true, colSpan: 1 }), fld.num('marks_obtained', 'Marks obtained', { required: true, colSpan: 1 }),
    fld.num('full_marks', 'Full marks', { colSpan: 1, nullable: false }), fld.text('subject_comment', 'Subject teacher comment'), fld.text('term_comment', 'Term final comment')],
  filters: [flt.sel('exam', 'Exam', 'exams'), flt.sel('student__school_class', 'Class', 'classes'), flt.sel('student__section', 'Section', 'sections'),
    flt.sel('subject', 'Subject', 'subjects'), flt.opts('status', 'Status', MARK_STATUS)],
  canEdit: (r) => r.status === 'draft',
}
const step = (name, label, from) => ({ name, label, tone: 'green', show: (r) => r.status === from })
const sendBack = { name: 'send_back', label: 'Send back', tone: 'amber', show: (r) => r.status !== 'draft', confirm: 'Send this mark back to draft for correction?' }
const commentCols = [col.label('exam', 'Exam'), col.label('student', 'Student'), col.label('subject', 'Subject'), col.text('subject_comment', 'Subject comment'), col.status()]
const termCols = [col.label('exam', 'Exam'), col.label('student', 'Student'), col.label('subject', 'Subject'), col.text('term_comment', 'Term comment'), col.status()]

/* ---------------- activities ---------------- */
const activities = {
  singular: 'activity', endpoint: '/campus/activities/', modalSize: 'lg',
  defaults: () => ({ start_date: today(), end_date: today(), fee: 0, requires_consent: false }),
  columns: [col.text('name', 'Activity'), col.label('category', 'Category'), col.date('start_date', 'From'), col.date('end_date', 'To'),
    col.label('coordinator', 'Coordinator'), col.money('fee', 'Fee', false), col.num('capacity', 'Seats'), col.bool('requires_consent', 'Consent')],
  fields: [fld.req('name', 'Name'), fld.sel('category', 'Category', 'lk.activity_category', { required: true, colSpan: 1 }), fld.sel('coordinator', 'Coordinator', 'teachers', { colSpan: 1 }),
    fld.date('start_date', 'Start date', { required: true, colSpan: 1 }), fld.date('end_date', 'End date', { required: true, colSpan: 1 }),
    fld.text('location', 'Location', { colSpan: 1 }), fld.num('fee', 'Fee (৳)', { colSpan: 1, nullable: false }), fld.num('capacity', 'Capacity', { colSpan: 1 }),
    fld.check('requires_consent', 'Needs parent consent', { colSpan: 1 }), fld.area('description', 'Description')],
  filters: [flt.sel('category', 'Category', 'lk.activity_category'), flt.from('start_date')],
}
const CONSENT = choices([['not_required', 'Not required'], ['pending', 'Pending'], ['sent', 'Form sent'], ['given', 'Given'], ['declined', 'Declined']])
const enroll = {
  singular: 'enrollment', endpoint: '/campus/activity-enrollments/',
  defaults: { consent: 'not_required' },
  itemLabel: (r) => `${r.student_label} → ${r.activity_label}`,
  columns: [col.label('activity', 'Activity'), col.label('student', 'Student'), col.status('consent', 'Consent'),
    { key: 'attended', label: 'Attended', render: (r) => (r.attended === null ? '—' : r.attended ? <Badge tone="green">Present</Badge> : <Badge tone="amber">Absent</Badge>) }],
  fields: [fld.sel('activity', 'Activity', 'activities', { required: true }), fld.sel('student', 'Student', 'students', { required: true }),
    fld.opts('consent', 'Consent', CONSENT, { colSpan: 1 }), fld.text('remarks', 'Remarks', { colSpan: 1 })],
  filters: [flt.sel('activity', 'Activity', 'activities'), flt.sel('student__school_class', 'Class', 'classes'), flt.opts('consent', 'Consent', CONSENT)],
}

/* ---------------- cafeteria ---------------- */
const CAFE_CAT = choices([['meal', 'Meal'], ['snack', 'Snack'], ['drink', 'Drink'], ['dessert', 'Dessert']])
const BUYER = choices([['student', 'Student'], ['staff', 'Staff'], ['guest', 'Guest']])
const PAY = choices([['cash', 'Cash'], ['card', 'Card'], ['account', 'Student account']])
const sales = {
  singular: 'sale', endpoint: '/campus/cafeteria-sales/',
  defaults: () => ({ date: today(), quantity: 1, buyer_type: 'student', payment: 'cash' }),
  columns: [col.date('date'), col.label('item', 'Item'), col.num('quantity', 'Qty', true), col.money('unit_price', 'Price', false), col.money('total', 'Total'),
    col.choice('buyer_type', 'Buyer'), { key: 'who', label: 'Name', render: (r) => r.student_label || r.employee_label || 'Guest' }, col.choice('payment', 'Payment')],
  fields: [fld.date('date', 'Date', { required: true, colSpan: 1 }), fld.sel('item', 'Item', 'cafeteria_items', { required: true, colSpan: 1 }),
    fld.num('quantity', 'Quantity', { required: true, colSpan: 1 }), fld.num('unit_price', 'Unit price (৳)', { colSpan: 1, hint: 'Empty = menu price' }),
    fld.opts('buyer_type', 'Buyer', BUYER, { colSpan: 1 }), fld.opts('payment', 'Payment', PAY, { colSpan: 1 }),
    fld.sel('student', 'Student', 'students', { showIf: (f) => f.buyer_type === 'student' }), fld.sel('employee', 'Staff', 'employees', { showIf: (f) => f.buyer_type === 'staff' })],
  filters: [flt.sel('item', 'Item', 'cafeteria_items'), flt.opts('buyer_type', 'Buyer', BUYER), flt.opts('payment', 'Payment', PAY), flt.from('date'), flt.to('date')],
}

/* ---------------- incidents & meetings ---------------- */
const INC_TYPE = choices([['behaviour', 'Behaviour'], ['injury', 'Injury / medical'], ['bullying', 'Bullying'], ['property', 'Property damage'], ['safety', 'Safety'], ['other', 'Other']])
const SEV = choices([['low', 'Low'], ['medium', 'Medium'], ['high', 'High']])
const INC_STATUS = choices([['open', 'Open'], ['in_progress', 'In progress'], ['resolved', 'Resolved']])
const incidents = {
  singular: 'incident', endpoint: '/campus/incidents/', modalSize: 'lg',
  defaults: () => ({ date: today(), incident_type: 'behaviour', severity: 'low', status: 'open' }),
  itemLabel: (r) => r.title,
  columns: [col.date('date'), col.text('title', 'Incident'), col.choice('incident_type', 'Type'), col.status('severity', 'Severity'), col.label('student', 'Student'),
    col.label('reported_by', 'Reported by'), col.bool('parent_informed', 'Parent told'), col.status()],
  fields: [fld.req('title', 'Title'), fld.date('date', 'Date', { required: true, colSpan: 1 }), fld.opts('incident_type', 'Type', INC_TYPE, { colSpan: 1 }),
    fld.opts('severity', 'Severity', SEV, { colSpan: 1 }), fld.opts('status', 'Status', INC_STATUS, { colSpan: 1 }),
    fld.sel('student', 'Student involved', 'students', { colSpan: 1 }), fld.sel('reported_by', 'Reported by', 'employees', { colSpan: 1 }),
    fld.text('location', 'Location', { colSpan: 1 }), fld.check('parent_informed', 'Parent informed', { colSpan: 1 }),
    fld.area('description', 'What happened', { required: true }), fld.area('action_taken', 'Action taken')],
  filters: [flt.opts('status', 'Status', INC_STATUS), flt.opts('severity', 'Severity', SEV), flt.opts('incident_type', 'Type', INC_TYPE), flt.from('date')],
  rowActions: [{ name: 'resolve', label: 'Resolve', tone: 'green', show: (r) => r.status !== 'resolved' }, { name: 'reopen', label: 'Reopen', tone: 'amber', show: (r) => r.status === 'resolved' }],
}
const MEET_STATUS = choices([['requested', 'Requested'], ['approved', 'Approved'], ['rejected', 'Rejected'], ['completed', 'Completed']])
const meetings = (type, title, extra = {}) => ({
  title, singular: 'meeting', endpoint: '/campus/meetings/', modalSize: 'lg', ordering: 'date',
  fixedParams: type ? { meeting_type: type } : {},
  defaults: () => ({ meeting_type: type || 'internal', date: today(), start_time: '10:00', status: type === 'parent' ? 'requested' : 'approved' }),
  itemLabel: (r) => r.title,
  columns: [col.date('date'), col.time('start_time', 'Time'), col.text('title', 'Meeting'), ...(type ? [] : [col.choice('meeting_type', 'Type')]),
    ...(type === 'internal' ? [col.text('participants', 'Participants')] : [col.label('student', 'Student'), col.text('requested_by', 'Requested by')]),
    col.label('host', 'Host'), col.text('location', 'Location'), col.status()],
  fields: [fld.req('title', 'Title'), ...(type ? [] : [fld.opts('meeting_type', 'Type', choices([['parent', 'Parent meeting'], ['internal', 'Internal meeting']]), { colSpan: 1 })]),
    fld.date('date', 'Date', { required: true, colSpan: 1 }), fld.time('start_time', 'Start', { required: true, colSpan: 1 }), fld.time('end_time', 'End', { colSpan: 1 }),
    fld.text('location', 'Location', { colSpan: 1 }), fld.sel('host', 'Host', 'employees', { colSpan: 1 }),
    ...(type === 'internal' ? [fld.area('participants', 'Participants')] : [fld.sel('student', 'Student', 'students', { colSpan: 1 }), fld.text('requested_by', 'Requested by', { colSpan: 1 })]),
    fld.area('agenda', 'Agenda'), fld.area('minutes', 'Minutes / outcome'), fld.opts('status', 'Status', MEET_STATUS, { colSpan: 1 })],
  filters: [flt.opts('status', 'Status', MEET_STATUS), flt.from('date'), flt.to('date')],
  rowActions: [
    { name: 'approve', label: 'Approve', tone: 'green', show: (r) => r.status === 'requested' },
    { name: 'reject', label: 'Reject', tone: 'red', show: (r) => r.status === 'requested' },
    { name: 'complete', label: 'Done', tone: 'blue', show: (r) => r.status === 'approved' },
  ],
  ...extra,
})

/* ---------------- email ---------------- */
const EMAIL_CAT = choices([['payment_received', 'Payment received'], ['payment_due', 'Payment due'], ['staff', 'Staff'], ['student', 'Student / parent'],
  ['activity', 'Activity'], ['transport', 'Transport'], ['attendance', 'Attendance']])
const email = (cat, title, extra = {}) => ({
  title, singular: 'email', endpoint: '/campus/email-logs/', modalSize: 'lg',
  fixedParams: cat ? { category: cat } : {},
  defaults: { category: cat || 'student' },
  itemLabel: (r) => r.subject,
  subtitle: 'Messages are queued here; connect an SMTP server in settings to deliver them.',
  columns: [col.text('subject', 'Subject'), ...(cat ? [] : [col.choice('category', 'Category')]), col.text('recipients', 'To'), col.label('school_class', 'Class'),
    { key: 'created_at', label: 'Created', render: (r) => new Date(r.created_at).toLocaleString('en-GB') }, col.status()],
  fields: [...(cat ? [] : [fld.opts('category', 'Category', EMAIL_CAT, { required: true, colSpan: 1 })]),
    fld.sel('school_class', 'Class (optional)', 'classes', { colSpan: 1 }), fld.area('recipients', 'Recipients', { required: true, hint: 'Comma-separated email addresses' }),
    fld.req('subject', 'Subject'), fld.area('body', 'Message', { required: true })],
  filters: [...(cat ? [] : [flt.opts('category', 'Category', EMAIL_CAT)]), flt.opts('status', 'Status', choices([['queued', 'Queued'], ['sent', 'Sent'], ['failed', 'Failed']]))],
  rowActions: [{ name: 'mark_sent', label: 'Mark sent', tone: 'green', show: (r) => r.status === 'queued' }],
  ...extra,
})

const teacherAssign = {
  singular: 'assignment', endpoint: '/campus/teacher-subjects/',
  columns: [col.label('teacher', 'Teacher'), col.label('subject', 'Subject'), col.label('school_class', 'Class'), { key: 'section', label: 'Section', render: (r) => r.section_label || 'All sections' }, col.label('session', 'Session')],
  fields: [fld.sel('session', 'Session', 'sessions', { required: true, colSpan: 1 }), fld.sel('teacher', 'Teacher', 'teachers', { required: true, colSpan: 1 }),
    fld.sel('subject', 'Subject', 'subjects', { required: true, colSpan: 1 }), fld.sel('school_class', 'Class', 'classes', { required: true, colSpan: 1 }),
    fld.sel('section', 'Section', 'sections', { colSpan: 1, optionFilter: sectionOfClass(), hint: 'Empty = all sections' })],
  filters: [flt.sel('session', 'Session', 'sessions'), flt.sel('teacher', 'Teacher', 'teachers'), flt.sel('school_class', 'Class', 'classes'), flt.sel('subject', 'Subject', 'subjects')],
}

export default {
  'school-calendar.calendar': { component: CalendarPage, title: 'Academic Calendar' },
  'school-calendar.create-event': screen(events, { title: 'Create Event', autoCreate: true }),
  'school-calendar.event-list': screen(events, { title: 'Events', initialFilters: () => ({ start_date__gte: daysAgo(30) }) }),

  'basic-settings.grade-book': exams,
  'basic-settings.assessment-configuration': screen(exams, { title: 'Assessment Configuration' }),
  [GB + 'report-card-dashboard']: screen(exams, { title: 'Report Card Dashboard', subtitle: 'Exams and whether results are published.' }),
  'basic-settings.grade-boundary': {
    title: 'Grade Boundaries', singular: 'grade', endpoint: '/campus/grade-boundaries/',
    columns: [col.text('grade', 'Grade'), { key: 'range', label: 'Range', render: (r) => `${Number(r.min_percent)}% – ${Number(r.max_percent)}%` }, col.text('grade_point', 'Grade point'), col.text('remarks', 'Remarks')],
    fields: [fld.req('grade', 'Grade', { colSpan: 1 }), fld.num('grade_point', 'Grade point', { required: true, colSpan: 1 }),
      fld.num('min_percent', 'Min %', { required: true, colSpan: 1 }), fld.num('max_percent', 'Max %', { required: true, colSpan: 1 }), fld.text('remarks', 'Remarks')],
  },
  'basic-settings.comment-bank': {
    title: 'Comment Bank', singular: 'comment', endpoint: '/campus/comment-bank/', defaults: { is_active: true },
    columns: [col.label('category', 'Category'), col.text('text', 'Comment'), col.active()],
    fields: [fld.sel('category', 'Category', 'lk.comment_category', { required: true }), fld.area('text', 'Comment', { required: true }), fld.check('is_active', 'Active')],
    filters: [flt.sel('category', 'Category', 'lk.comment_category')],
  },
  'basic-settings.subject-comment-setup-basic': screen(marks, { title: 'Subject Comment Setup', noCreate: true, columns: commentCols }),
  'basic-settings.class-teacher-assign': {
    title: 'Class Teacher Assign', singular: 'class teacher', endpoint: '/campus/class-teachers/',
    columns: [col.label('session', 'Session'), col.label('school_class', 'Class'), col.label('section', 'Section'), col.label('teacher', 'Class teacher')],
    fields: [fld.sel('session', 'Session', 'sessions', { required: true, colSpan: 1 }), fld.sel('teacher', 'Teacher', 'teachers', { required: true, colSpan: 1 }),
      fld.sel('school_class', 'Class', 'classes', { required: true, colSpan: 1 }), fld.sel('section', 'Section', 'sections', { required: true, colSpan: 1, optionFilter: sectionOfClass() })],
    filters: [flt.sel('session', 'Session', 'sessions'), flt.sel('school_class', 'Class', 'classes'), flt.sel('teacher', 'Teacher', 'teachers')],
  },
  'basic-settings.teachers-subject-assign': screen(teacherAssign, { title: 'Teachers’ Subject Assign' }),
  'basic-settings.class-subject-teacher-report': screen(teacherAssign, { title: 'Class / Subject Teacher Report', readOnly: true }),

  [GB + 'grade-book-mark-entry']: screen(marks, { title: 'Mark Entry', rowActions: [step('check', 'Submit for check', 'draft')] }),
  [GB + 'evaluation-report-card']: screen(marks, { title: 'Evaluation / Report Card', readOnly: true, fixedParams: { status: 'final' } }),
  [GB + 'report-card-approvalhok']: screen(marks, { title: 'Report Card Approval (HOK)', noCreate: true, initialFilters: { status: 'checked' }, rowActions: [step('approve', 'Approve', 'checked'), sendBack] }),
  [GB + 'report-card-approvalhoa']: screen(marks, { title: 'Report Card Approval (HOA)', noCreate: true, initialFilters: { status: 'approved' }, rowActions: [step('finalize', 'Finalize', 'approved'), sendBack] }),
  [GB + 'report-card-dashboard-new']: screen(marks, { title: 'Result Overview', readOnly: true }),
  [GB + 'subject-comment-checking']: screen(marks, { title: 'Subject Comment Checking', noCreate: true, columns: commentCols, initialFilters: { status: 'draft' }, rowActions: [step('check', 'Checked', 'draft')] }),
  [GB + 'subject-comment-approval']: screen(marks, { title: 'Subject Comment Approval', noCreate: true, columns: commentCols, initialFilters: { status: 'checked' }, rowActions: [step('approve', 'Approve', 'checked'), sendBack] }),
  [GB + 'term-final-comment-entry']: screen(marks, { title: 'Term Final Comment Entry', noCreate: true, columns: termCols }),
  [GB + 'term-final-comment-checking']: screen(marks, { title: 'Term Final Comment Checking', noCreate: true, columns: termCols, initialFilters: { status: 'draft' }, rowActions: [step('check', 'Checked', 'draft')] }),
  [GB + 'term-final-comment-approval']: screen(marks, { title: 'Term Final Comment Approval', noCreate: true, columns: termCols, initialFilters: { status: 'checked' }, rowActions: [step('approve', 'Approve', 'checked'), sendBack] }),

  [AM + 'create-activity-event']: screen(activities, { title: 'Create Activity / Event', autoCreate: true }),
  [AM + 'activity-event-list']: screen(activities, { title: 'Activities & Events' }),
  [AM + 'event-enrollment']: screen(enroll, { title: 'Event Enrollment' }),
  [AM + 'participant-list']: screen(enroll, { title: 'Participants', readOnly: true }),
  [AM + 'send-consent-form']: screen(enroll, { title: 'Send Consent Form', noCreate: true, initialFilters: { consent: 'pending' }, rowActions: [{ name: 'send_consent', label: 'Send form', tone: 'blue', show: (r) => r.consent === 'pending' }] }),
  [AM + 'manual-consent']: screen(enroll, {
    title: 'Manual Consent', noCreate: true, rowActions: [
      { name: 'consent_given', label: 'Given', tone: 'green', show: (r) => ['pending', 'sent'].includes(r.consent) },
      { name: 'consent_declined', label: 'Declined', tone: 'red', show: (r) => ['pending', 'sent'].includes(r.consent) },
    ],
  }),
  [AM + 'activity-attendance']: screen(enroll, {
    title: 'Activity Attendance', noCreate: true, rowActions: [
      { name: 'mark_present', label: 'Present', tone: 'green', show: (r) => r.attended !== true },
      { name: 'mark_absent', label: 'Absent', tone: 'amber', show: (r) => r.attended !== false },
    ],
  }),
  [AM + 'attendance-reportactivity']: screen(enroll, { title: 'Activity Attendance Report', readOnly: true, filters: [...enroll.filters, flt.bool('attended', 'Attended')] }),
  [AM + 'activity-list-by-student']: screen(enroll, { title: 'Activities by Student', readOnly: true, ordering: 'student', filters: [flt.sel('student', 'Student', 'students'), flt.sel('student__school_class', 'Class', 'classes')] }),
  [AM + 'student-didnt-enrolled']: screen(enroll, { title: 'Declined / No Consent', readOnly: true, fixedParams: { consent: 'declined' } }),

  'cafeteria.cafeteria-item-setup': {
    title: 'Cafeteria Items', singular: 'item', endpoint: '/campus/cafeteria-items/', defaults: { category: 'snack', is_available: true },
    columns: [col.text('name', 'Item'), col.choice('category', 'Category'), col.money('price', 'Price', false), col.bool('is_available', 'Available')],
    fields: [fld.req('name', 'Name'), fld.opts('category', 'Category', CAFE_CAT, { colSpan: 1 }), fld.num('price', 'Price (৳)', { required: true, colSpan: 1 }), fld.check('is_available', 'Available')],
    filters: [flt.opts('category', 'Category', CAFE_CAT), flt.bool('is_available', 'Available')],
  },
  'cafeteria.sales-and-orders': screen(sales, { title: 'Sales & Orders', initialFilters: () => ({ date__gte: today() }) }),
  'cafeteria.cafeteria-report': screen(sales, { title: 'Cafeteria Report', readOnly: true, initialFilters: () => ({ date__gte: daysAgo(30) }) }),

  'incident-management.incident-entry': screen(incidents, { title: 'Incident Entry', autoCreate: true }),
  'incident-management.incident-list': screen(incidents, { title: 'Incidents' }),

  'meeting-register.parent-meeting-approval': meetings('parent', 'Parent Meeting Requests', { initialFilters: { status: 'requested' } }),
  'meeting-register.create-internal-meeting': meetings('internal', 'Internal Meetings'),
  'meeting-register.todays-meeting-schedule': meetings(null, 'Today’s Meetings', { fixedParams: () => ({ date: today() }), noCreate: true }),

  [EN + 'payment-received-email']: email('payment_received', 'Payment Received Emails'),
  [EN + 'payment-due-email']: email('payment_due', 'Payment Due Emails'),
  [EN + 'staff-email-compose']: email('staff', 'Staff Email', { autoCreate: true }),
  [EN + 'student-email-compose']: email('student', 'Student / Parent Email', { autoCreate: true }),
  [EN + 'activity-email-compose']: email('activity', 'Activity Email', { autoCreate: true }),
  [EN + 'transport-email-compose']: email('transport', 'Transport Email', { autoCreate: true }),
  [EN + 'email-log']: email(null, 'Email Log'),
  'student-attendance.manual-attendance-email-noti': email('attendance', 'Attendance Email Notifications'),
}
