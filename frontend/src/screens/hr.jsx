import { choices, col, daysAgo, fld, flt, monthStart, screen, today } from './helpers'

const EMP = 'hr-and-attendance.employee.'
const LV = 'hr-and-attendance.leave-management.'
const INC = 'hr-and-attendance.increment.'
const RPT = 'hr-mis-reports.hr-and-attendance-report.'

const GENDER = choices([['male', 'Male'], ['female', 'Female'], ['other', 'Other']])
const EMP_STATUS = choices([['active', 'Active'], ['inactive', 'Inactive'], ['released', 'Released']])
const ATT = choices([['present', 'Present'], ['late', 'Late'], ['absent', 'Absent'], ['leave', 'On leave'], ['half_day', 'Half day']])
const APPROVAL = choices([['pending', 'Pending'], ['approved', 'Approved'], ['rejected', 'Rejected']])
const HOLIDAY = choices([['public', 'Public holiday'], ['school', 'School holiday'], ['optional', 'Optional']])
const PAY_STATUS = choices([['pending', 'Pending'], ['paid', 'Paid']])

const empName = (r) => `${r.first_name} ${r.last_name || ''}`.trim()

/* ---------------- employees ---------------- */
const employees = {
  singular: 'employee',
  endpoint: '/hr/employees/',
  modalSize: 'lg',
  fixedParams: { status: 'active' },
  defaults: () => ({ status: 'active', join_date: today(), is_teacher: false }),
  itemLabel: (r) => `${empName(r)} (${r.employee_id})`,
  columns: [
    col.two('first_name', 'Employee', empName, (r) => r.employee_id),
    col.label('designation', 'Designation'), col.label('department', 'Department'), col.text('phone', 'Phone'),
    col.date('join_date', 'Joined'), col.money('basic_salary', 'Basic salary', false), col.status(),
  ],
  fields: [
    fld.req('employee_id', 'Employee ID', { colSpan: 1 }), fld.opts('gender', 'Gender', GENDER, { required: true, colSpan: 1 }),
    fld.req('first_name', 'First name', { colSpan: 1 }), fld.text('last_name', 'Last name', { colSpan: 1 }),
    fld.date('date_of_birth', 'Date of birth', { colSpan: 1 }), fld.text('blood_group', 'Blood group', { colSpan: 1 }),
    fld.sel('designation', 'Designation', 'lk.designation', { required: true, colSpan: 1 }),
    fld.sel('department', 'Department', 'lk.department', { colSpan: 1 }),
    fld.sel('hr_section', 'HR section', 'lk.hr_section', { colSpan: 1 }),
    fld.sel('employment_status', 'Employment status', 'lk.employment_status', { colSpan: 1 }),
    fld.sel('shift', 'Shift', 'shifts', { colSpan: 1, optionFilter: (o) => o.kind === 'staff' }),
    fld.date('join_date', 'Joining date', { required: true, colSpan: 1 }),
    fld.num('basic_salary', 'Basic salary (৳)', { colSpan: 1, nullable: false }), fld.check('is_teacher', 'Teaches classes', { colSpan: 1 }),
    fld.text('phone', 'Phone', { colSpan: 1 }), fld.text('email', 'Email', { type: 'email', colSpan: 1 }),
    fld.area('present_address', 'Address'), fld.sel('district', 'District', 'lk.district', { colSpan: 1 }),
    fld.sel('bank', 'Bank', 'lk.bank', { colSpan: 1 }), fld.text('bank_account_no', 'Bank account no.', { colSpan: 1 }),
    fld.opts('status', 'Status', EMP_STATUS, { colSpan: 1 }),
  ],
  filters: [flt.sel('designation', 'Designation', 'lk.designation'), flt.sel('department', 'Department', 'lk.department'),
    flt.opts('gender', 'Gender', GENDER), flt.bool('is_teacher', 'Teacher')],
}

/* ---------------- shifts ---------------- */
const shift = (kind, title) => ({
  title,
  singular: 'shift',
  endpoint: '/hr/shifts/',
  fixedParams: { kind },
  defaults: { kind, is_active: true, late_after_minutes: 10, working_days: 'Sun,Mon,Tue,Wed,Thu' },
  columns: [col.text('name', 'Shift'), col.time('start_time', 'Starts'), col.time('end_time', 'Ends'), col.num('late_after_minutes', 'Late after (min)'), col.text('working_days', 'Days'), col.active()],
  fields: [fld.req('name', 'Name'), fld.time('start_time', 'Start time', { required: true, colSpan: 1 }), fld.time('end_time', 'End time', { required: true, colSpan: 1 }),
    fld.num('late_after_minutes', 'Late after (minutes)', { colSpan: 1, nullable: false }), fld.text('working_days', 'Working days', { colSpan: 1 }), fld.check('is_active', 'Active')],
})

/* ---------------- leave ---------------- */
const leaves = {
  singular: 'leave application',
  endpoint: '/hr/leaves/',
  defaults: () => ({ start_date: today(), end_date: today(), status: 'pending' }),
  itemLabel: (r) => `${r.employee_label} ${r.start_date}`,
  columns: [col.label('employee', 'Employee'), col.label('leave_type', 'Type'), col.date('start_date', 'From'), col.date('end_date', 'To'),
    col.num('days', 'Days', true), col.text('reason', 'Reason'), col.status()],
  fields: [fld.sel('employee', 'Employee', 'employees', { required: true }), fld.sel('leave_type', 'Leave type', 'lk.leave_type', { required: true }),
    fld.date('start_date', 'From', { required: true, colSpan: 1 }), fld.date('end_date', 'To', { required: true, colSpan: 1 }), fld.area('reason', 'Reason'), fld.text('remarks', 'Remarks')],
  filters: [flt.sel('employee', 'Employee', 'employees'), flt.sel('leave_type', 'Type', 'lk.leave_type'), flt.opts('status', 'Status', APPROVAL), flt.from('start_date'), flt.to('start_date')],
  rowActions: [
    { name: 'approve', label: 'Approve', tone: 'green', show: (r) => r.status === 'pending' },
    { name: 'reject', label: 'Reject', tone: 'red', show: (r) => r.status === 'pending' },
  ],
}

/* ---------------- attendance ---------------- */
const empAttendance = {
  singular: 'attendance entry',
  endpoint: '/hr/employee-attendance/',
  defaults: () => ({ date: today(), status: 'present', in_time: '07:30' }),
  itemLabel: (r) => `${r.employee_label} ${r.date}`,
  columns: [col.date('date'), col.label('employee', 'Employee'), col.time('in_time', 'In'), col.time('out_time', 'Out'), col.status(), col.text('remarks', 'Remarks')],
  fields: [fld.sel('employee', 'Employee', 'employees', { required: true }), fld.date('date', 'Date', { required: true, colSpan: 1 }),
    fld.opts('status', 'Status', ATT, { required: true, colSpan: 1 }), fld.time('in_time', 'In time', { colSpan: 1 }), fld.time('out_time', 'Out time', { colSpan: 1 }), fld.text('remarks', 'Remarks')],
  filters: [flt.sel('employee', 'Employee', 'employees'), flt.sel('employee__department', 'Department', 'lk.department'), flt.opts('status', 'Status', ATT), flt.from('date'), flt.to('date')],
}

/* ---------------- increments ---------------- */
const increments = {
  singular: 'increment',
  endpoint: '/hr/increments/',
  defaults: () => ({ kind: 'increment', effective_date: today(), status: 'pending' }),
  columns: [col.label('employee', 'Employee'), col.choice('kind', 'Type'), col.date('effective_date', 'Effective'), col.money('previous_salary', 'Previous', false),
    col.money('increment_amount', 'Increment'), col.label('new_designation', 'New designation'), col.status()],
  fields: [fld.sel('employee', 'Employee', 'employees', { required: true }), fld.opts('kind', 'Type', choices([['increment', 'Increment'], ['promotion', 'Promotion']]), { colSpan: 1 }),
    fld.date('effective_date', 'Effective date', { required: true, colSpan: 1 }), fld.num('increment_amount', 'Increment amount (৳)', { required: true, colSpan: 1 }),
    fld.sel('new_designation', 'New designation', 'lk.designation', { colSpan: 1, showIf: (f) => f.kind === 'promotion' }), fld.text('remarks', 'Remarks')],
  filters: [flt.sel('employee', 'Employee', 'employees'), flt.opts('kind', 'Type', choices([['increment', 'Increment'], ['promotion', 'Promotion']])), flt.opts('status', 'Status', APPROVAL)],
  rowActions: [
    { name: 'approve', label: 'Approve', tone: 'green', show: (r) => r.status === 'pending', confirm: 'Approving updates the employee’s basic salary (and designation for promotions).' },
    { name: 'reject', label: 'Reject', tone: 'red', show: (r) => r.status === 'pending' },
  ],
  canEdit: (r) => r.status === 'pending',
}

/* ---------------- payroll adjustments ---------------- */
const adjustment = (kind, title, extra = {}) => ({
  title,
  singular: 'entry',
  endpoint: '/hr/payroll-adjustments/',
  fixedParams: { kind },
  defaults: () => ({ kind, month: monthStart(), status: 'pending' }),
  columns: [col.label('employee', 'Employee'), col.date('month', 'Month'), col.text('title', 'Title'), col.money('amount'), col.status()],
  fields: [fld.sel('employee', 'Employee', 'employees', { required: true }), fld.date('month', 'Salary month', { required: true, colSpan: 1 }),
    fld.num('amount', 'Amount (৳)', { required: true, colSpan: 1 }), fld.text('title', 'Title'), fld.opts('status', 'Status', PAY_STATUS, { colSpan: 1 }), fld.text('remarks', 'Remarks')],
  filters: [flt.sel('employee', 'Employee', 'employees'), flt.opts('status', 'Status', PAY_STATUS), flt.from('month'), flt.to('month')],
  rowActions: [{ name: 'mark_paid', label: 'Mark paid', tone: 'green', show: (r) => r.status === 'pending' }],
  ...extra,
})

const holidays = {
  singular: 'holiday',
  endpoint: '/hr/holidays/',
  defaults: () => ({ holiday_type: 'public', start_date: today(), end_date: today() }),
  itemLabel: (r) => r.title,
  columns: [col.text('title', 'Holiday'), col.choice('holiday_type', 'Type'), col.date('start_date', 'From'), col.date('end_date', 'To'), col.label('employee', 'Employee')],
  fields: [fld.req('title', 'Title'), fld.opts('holiday_type', 'Type', HOLIDAY, { colSpan: 1 }),
    fld.date('start_date', 'From', { required: true, colSpan: 1 }), fld.date('end_date', 'To', { required: true, colSpan: 1 }), fld.text('description', 'Description')],
  filters: [flt.opts('holiday_type', 'Type', HOLIDAY), flt.from('start_date')],
}

export default {
  [EMP + 'employee-list']: screen(employees, { title: 'Employees' }),
  [EMP + 'create-employee']: screen(employees, { title: 'Create Employee', autoCreate: true }),
  [EMP + 'update-employee-data']: screen(employees, { title: 'Update Employee Data', noCreate: true, noDelete: true }),
  [EMP + 'inactive-employee-list']: screen(employees, {
    title: 'Inactive & Released Employees', fixedParams: {}, initialFilters: { status: 'inactive' }, noCreate: true,
    filters: [flt.opts('status', 'Status', EMP_STATUS), flt.sel('designation', 'Designation', 'lk.designation')],
    columns: [...employees.columns, col.date('release_date', 'Released')],
    rowActions: [{ name: 'reappoint', label: 'Re-appoint', tone: 'green' }],
  }),
  [EMP + 'release-re-appointment']: screen(employees, {
    title: 'Release / Re-appointment', fixedParams: {}, noCreate: true, noDelete: true,
    filters: [flt.opts('status', 'Status', EMP_STATUS), flt.sel('designation', 'Designation', 'lk.designation')],
    rowActions: [
      { name: 'release', label: 'Release', tone: 'red', show: (r) => r.status === 'active', confirm: 'Release this employee? They will be marked as released today.' },
      { name: 'reappoint', label: 'Re-appoint', tone: 'green', show: (r) => r.status !== 'active' },
    ],
  }),
  [RPT + 'employee-details']: screen(employees, { title: 'Employee Details', readOnly: true }),
  [RPT + 'employee-list-report']: screen(employees, { title: 'Employee List Report', readOnly: true, fixedParams: {}, filters: [...employees.filters, flt.opts('status', 'Status', EMP_STATUS)] }),
  [RPT + 'id-card-print']: screen(employees, {
    title: 'Employee ID Cards', readOnly: true, subtitle: 'Export to print ID cards.',
    columns: [col.text('employee_id', 'ID'), col.two('first_name', 'Name', empName, (r) => r.designation_label), col.text('blood_group', 'Blood'), col.text('phone', 'Phone')],
  }),

  'hr-settings.shift.create-shift': screen(shift('staff', 'Staff Shifts'), { autoCreate: true }),
  'hr-settings.shift.shift-list': shift('staff', 'Staff Shifts'),
  'basic-settings.class-shift-setup': shift('class', 'Class Shifts'),
  'student-management.school-timing': shift('class', 'School Timing'),

  'hr-and-attendance.holiday-entry-all': screen(holidays, { title: 'Holidays (All)', fixedParams: { employee__isnull: 'true' } }),
  'hr-and-attendance.holiday-emp-wise': screen(holidays, {
    title: 'Employee-wise Holidays', fixedParams: { employee__isnull: 'false' },
    fields: [fld.sel('employee', 'Employee', 'employees', { required: true }), ...holidays.fields],
  }),

  [LV + 'leave-application']: screen(leaves, { title: 'Leave Application', autoCreate: true }),
  [LV + 'leave-applicationhr']: screen(leaves, { title: 'Leave Application (HR)' }),
  [LV + 'leave-list-hr']: screen(leaves, { title: 'Leave List' }),
  [LV + 'leave-application-approve']: screen(leaves, { title: 'Leave Approval', noCreate: true, initialFilters: { status: 'pending' } }),
  [LV + 'leave-process']: screen(leaves, { title: 'Leave Process', noCreate: true, initialFilters: { status: 'approved' } }),
  [LV + 'leave-balance']: screen(leaves, { title: 'Leave Taken', subtitle: 'Approved leave by employee and type.', readOnly: true, fixedParams: { status: 'approved' } }),
  [RPT + 'leave-report']: screen(leaves, { title: 'Leave Report', readOnly: true }),

  'hr-and-attendance.manual-attendance.entry-manual-attendance': screen(empAttendance, { title: 'Manual Attendance Entry', autoCreate: true, initialFilters: () => ({ date__gte: today() }) }),
  'hr-and-attendance.manual-attendance.manual-atten-list': screen(empAttendance, { title: 'Manual Attendance List' }),
  [RPT + 'daily-attendance']: screen(empAttendance, { title: 'Daily Attendance', readOnly: true, initialFilters: () => ({ date__gte: today(), date__lte: today() }) }),
  [RPT + 'monthly-attendance']: screen(empAttendance, { title: 'Monthly Attendance', readOnly: true, initialFilters: () => ({ date__gte: monthStart() }) }),
  [RPT + 'time-card']: screen(empAttendance, { title: 'Time Card', readOnly: true, initialFilters: () => ({ date__gte: daysAgo(30) }) }),
  'hr-mis-reports.employee-time-card': screen(empAttendance, { title: 'Employee Time Card', readOnly: true, initialFilters: () => ({ date__gte: daysAgo(30) }) }),

  [INC + 'increment']: screen(increments, { title: 'Increment', fixedParams: { kind: 'increment' }, defaults: () => ({ kind: 'increment', effective_date: today() }) }),
  [INC + 'increment-and-promotion']: screen(increments, { title: 'Increment & Promotion' }),
  [INC + 'increment-list']: screen(increments, { title: 'Increment List', readOnly: true }),
  [INC + 'increment-approval']: screen(increments, { title: 'Increment Approval', noCreate: true, initialFilters: { status: 'pending' } }),

  'payroll.salary-addition.salary-addition-list': adjustment('addition', 'Salary Additions'),
  'payroll.salary-addition.addition-salary': adjustment('addition', 'Add Salary Addition', { autoCreate: true }),
  'payroll.salary-addition.night-allowance': adjustment('night_allowance', 'Night Allowance'),
  'payroll.salary-deduction': adjustment('deduction', 'Salary Deductions'),
  'payroll.salary-advance.festival-advance': adjustment('festival_advance', 'Festival Advance'),
  'payroll.salary-advance.token-money': adjustment('token_money', 'Token Money'),
  'payroll.festival-bonus.festival-bonus-manual': adjustment('festival_bonus', 'Festival Bonus (Manual)'),
  'payroll.festival-bonus.festival-bonus-report': adjustment('festival_bonus', 'Festival Bonus Report', { readOnly: true }),
  'payroll.festival-bonus.bonus-pending': adjustment('festival_bonus', 'Pending Festival Bonus', { noCreate: true, initialFilters: { status: 'pending' } }),
  'payroll.team-lead-bonus.team-lead-entry': adjustment('team_lead_bonus', 'Team Lead Bonus Entry'),
  'payroll.team-lead-bonus.team-lead-report': adjustment('team_lead_bonus', 'Team Lead Bonus Report', { readOnly: true }),
  'payroll.award-bonus.award-bonus-list': adjustment('award_bonus', 'Award Bonus'),
  'payroll.award-bonus.award-bonus-report': adjustment('award_bonus', 'Award Bonus Report', { readOnly: true }),
  'payroll.loan-management': {
    title: 'Loan Management', singular: 'loan', endpoint: '/hr/loans/',
    defaults: () => ({ issued_on: today(), status: 'active', repaid_amount: 0 }),
    columns: [col.label('employee', 'Employee'), col.date('issued_on', 'Issued'), col.money('amount', 'Loan'), col.money('monthly_installment', 'Installment', false),
      col.money('repaid_amount', 'Repaid'), { key: 'outstanding', label: 'Outstanding', align: 'right', render: (r) => `৳ ${(Number(r.amount) - Number(r.repaid_amount)).toLocaleString('en-IN')}` }, col.status()],
    fields: [fld.sel('employee', 'Employee', 'employees', { required: true }), fld.date('issued_on', 'Issued on', { required: true, colSpan: 1 }),
      fld.num('amount', 'Loan amount (৳)', { required: true, colSpan: 1 }), fld.num('monthly_installment', 'Monthly installment (৳)', { required: true, colSpan: 1 }),
      fld.num('repaid_amount', 'Repaid so far (৳)', { colSpan: 1, nullable: false }), fld.text('remarks', 'Remarks')],
    filters: [flt.sel('employee', 'Employee', 'employees'), flt.opts('status', 'Status', choices([['active', 'Active'], ['closed', 'Closed']]))],
    rowActions: [{ name: 'close', label: 'Close', tone: 'amber', show: (r) => r.status === 'active', confirm: 'Close this loan?' }],
  },
}
