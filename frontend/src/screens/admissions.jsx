import { choices, col, fld, flt, screen, today } from './helpers'

const SOURCES = choices([['walk_in', 'Walk-in'], ['phone', 'Phone'], ['website', 'Website'], ['referral', 'Referral'], ['social', 'Social media']])
const ENQ_STATUS = choices([['new', 'New'], ['contacted', 'Contacted'], ['visited', 'Visited campus'], ['applied', 'Applied'], ['closed', 'Closed']])
const APP_STATUS = choices([['pending', 'Pending'], ['approved', 'Approved'], ['rejected', 'Rejected'], ['admitted', 'Admitted']])
const GENDER = choices([['male', 'Male'], ['female', 'Female'], ['other', 'Other']])

const enquiry = {
  singular: 'enquiry',
  endpoint: '/admissions/enquiries/',
  modalSize: 'lg',
  defaults: () => ({ enquiry_date: today(), source: 'walk_in', status: 'new' }),
  itemLabel: (r) => `${r.enquiry_no} ${r.student_name}`,
  columns: [
    col.text('enquiry_no', 'No.', { nowrap: true }),
    col.date('enquiry_date'),
    col.two('student_name', 'Student / guardian', (r) => r.student_name, (r) => `${r.guardian_name} · ${r.phone}`),
    col.label('class_interested', 'Class'),
    col.choice('source', 'Source'),
    col.date('follow_up_date', 'Follow-up'),
    col.status(),
  ],
  fields: [
    fld.req('student_name', 'Student name', { colSpan: 1 }),
    fld.sel('class_interested', 'Class interested', 'classes', { colSpan: 1 }),
    fld.req('guardian_name', 'Guardian name', { colSpan: 1 }),
    fld.req('phone', 'Phone', { colSpan: 1 }),
    fld.text('email', 'Email', { type: 'email', colSpan: 1 }),
    fld.opts('source', 'Source', SOURCES, { colSpan: 1 }),
    fld.date('enquiry_date', 'Enquiry date', { colSpan: 1, nullable: false }),
    fld.date('follow_up_date', 'Follow-up date', { colSpan: 1 }),
    fld.opts('status', 'Status', ENQ_STATUS, { colSpan: 1 }),
    fld.area('notes', 'Notes'),
  ],
  filters: [flt.opts('status', 'Status', ENQ_STATUS), flt.opts('source', 'Source', SOURCES), flt.sel('class_interested', 'Class', 'classes'),
    flt.from('enquiry_date'), flt.to('enquiry_date')],
}

const applications = {
  title: 'Admission Applications',
  singular: 'application',
  endpoint: '/admissions/applications/',
  modalSize: 'lg',
  defaults: () => ({ applied_on: today(), status: 'pending' }),
  itemLabel: (r) => `${r.application_no} ${r.student_name}`,
  columns: [
    col.text('application_no', 'No.', { nowrap: true }),
    col.date('applied_on', 'Applied'),
    col.two('student_name', 'Applicant', (r) => r.student_name, (r) => `${r.gender_display} · DOB ${r.date_of_birth || '—'}`),
    col.label('school_class', 'Class'),
    col.label('session', 'Session'),
    col.two('guardian_name', 'Guardian', (r) => r.guardian_name, (r) => r.phone),
    col.status(),
  ],
  fields: [
    fld.req('student_name', 'Student name', { colSpan: 1 }),
    fld.opts('gender', 'Gender', GENDER, { required: true, colSpan: 1 }),
    fld.date('date_of_birth', 'Date of birth', { colSpan: 1 }),
    fld.sel('session', 'Session', 'sessions', { required: true, colSpan: 1 }),
    fld.sel('school_class', 'Class', 'classes', { required: true, colSpan: 1 }),
    fld.date('applied_on', 'Applied on', { colSpan: 1, nullable: false }),
    fld.req('guardian_name', 'Guardian name', { colSpan: 1 }),
    fld.req('phone', 'Phone', { colSpan: 1 }),
    fld.text('email', 'Email', { type: 'email', colSpan: 1 }),
    fld.text('previous_school', 'Previous school', { colSpan: 1 }),
    fld.area('address', 'Address'),
    fld.opts('status', 'Status', APP_STATUS, { colSpan: 1 }),
    fld.area('remarks', 'Remarks'),
  ],
  filters: [flt.opts('status', 'Status', APP_STATUS), flt.sel('session', 'Session', 'sessions'), flt.sel('school_class', 'Class', 'classes'),
    flt.from('applied_on'), flt.to('applied_on')],
  rowActions: [
    { name: 'approve', label: 'Approve', tone: 'green', show: (r) => r.status === 'pending' },
    { name: 'reject', label: 'Reject', tone: 'red', show: (r) => r.status === 'pending', confirm: 'Reject this application?' },
    { name: 'mark_admitted', label: 'Admitted', tone: 'blue', show: (r) => r.status === 'approved' },
  ],
}

export default {
  'admission-management.enquiry-list': screen(enquiry, { title: 'Enquiries' }),
  'admission-management.enquiry-dashboard': screen(enquiry, {
    title: 'Enquiry Dashboard', subtitle: 'Open enquiries that still need a follow-up.', initialFilters: { status: 'new' },
  }),
  'admission-management.admission-applied-list': applications,
}
