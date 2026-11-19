import { choices, col, fld, flt, screen, today } from './helpers'

const LM = 'library-management.'
const ISSUE_STATUS = choices([['issued', 'Issued'], ['returned', 'Returned'], ['lost', 'Lost']])

const books = {
  singular: 'book',
  endpoint: '/library/books/',
  modalSize: 'lg',
  defaults: () => ({ copies: 1, received_on: today(), is_active: true, price: 0 }),
  itemLabel: (r) => r.title,
  columns: [
    col.text('accession_no', 'Acc. no.', { nowrap: true }),
    col.two('title', 'Book', (r) => r.title, (r) => r.author || ''),
    col.label('category', 'Category'), col.text('rack', 'Rack'), col.num('copies', 'Copies', true),
    { key: 'available', label: 'Available', align: 'right', total: true, render: (r) => <span className={r.available ? '' : 'font-semibold text-rose-600'}>{r.available}</span> },
    col.active(),
  ],
  fields: [
    fld.req('accession_no', 'Accession no.', { colSpan: 1 }), fld.text('isbn', 'ISBN', { colSpan: 1 }),
    fld.req('title', 'Title'), fld.text('author', 'Author', { colSpan: 1 }), fld.sel('category', 'Category', 'lk.book_category', { colSpan: 1 }),
    fld.text('publisher', 'Publisher', { colSpan: 1 }), fld.text('edition', 'Edition', { colSpan: 1 }),
    fld.text('rack', 'Rack', { colSpan: 1 }), fld.num('copies', 'Copies', { colSpan: 1, nullable: false }),
    fld.num('price', 'Price (৳)', { colSpan: 1, nullable: false }), fld.date('received_on', 'Received on', { colSpan: 1, nullable: false }),
    fld.text('source', 'Source (purchase, donation…)', { colSpan: 1 }), fld.check('is_active', 'Active', { colSpan: 1 }),
  ],
  filters: [flt.sel('category', 'Category', 'lk.book_category'), flt.bool('is_active', 'Active'), flt.from('received_on', 'Received from')],
}

const BORROWER = choices([['student', 'Student'], ['staff', 'Staff']])
const issues = {
  singular: 'book issue',
  endpoint: '/library/book-issues/',
  defaults: () => {
    const due = new Date(Date.now() + 14 * 864e5).toISOString().slice(0, 10)
    return { borrower_type: 'student', issue_date: today(), due_date: due, status: 'issued', fine: 0 }
  },
  itemLabel: (r) => r.book_label,
  columns: [
    col.label('book', 'Book'),
    { key: 'borrower', label: 'Borrower', render: (r) => r.student_label || r.employee_label || '—' },
    col.choice('borrower_type', 'Type'), col.date('issue_date', 'Issued'), col.date('due_date', 'Due'), col.date('return_date', 'Returned'),
    col.money('fine', 'Fine'), col.bool('fine_paid', 'Fine paid'), col.status(),
  ],
  fields: [
    fld.sel('book', 'Book', 'books', { required: true }),
    fld.opts('borrower_type', 'Borrower type', BORROWER, { colSpan: 1 }),
    fld.sel('student', 'Student', 'students', { colSpan: 1, showIf: (f) => f.borrower_type === 'student' }),
    fld.sel('employee', 'Staff member', 'employees', { colSpan: 1, showIf: (f) => f.borrower_type === 'staff' }),
    fld.date('issue_date', 'Issue date', { required: true, colSpan: 1 }), fld.date('due_date', 'Due date', { required: true, colSpan: 1 }),
    fld.num('fine', 'Fine (৳)', { colSpan: 1, nullable: false }), fld.check('fine_paid', 'Fine paid', { colSpan: 1 }), fld.text('remarks', 'Remarks'),
  ],
  filters: [flt.opts('status', 'Status', ISSUE_STATUS), flt.opts('borrower_type', 'Borrower', BORROWER), flt.bool('overdue', 'Overdue'), flt.from('issue_date')],
  rowActions: [
    { name: 'return_book', label: 'Return', tone: 'green', show: (r) => r.status === 'issued' },
    { name: 'collect_fine', label: 'Collect fine', tone: 'blue', show: (r) => Number(r.fine) > 0 && !r.fine_paid },
    { name: 'mark_lost', label: 'Lost', tone: 'red', show: (r) => r.status === 'issued', confirm: 'Mark this book as lost?' },
  ],
}

export default {
  [LM + 'book']: screen(books, { title: 'Books' }),
  [LM + 'register']: screen(books, { title: 'Book Register', readOnly: true }),
  [LM + 'book-receive']: screen(books, { title: 'Book Receive', autoCreate: true }),
  [LM + 'barcode-print']: screen(books, { title: 'Barcode Print', readOnly: true, subtitle: 'Export accession numbers to your label printer.' }),
  [LM + 'books-stock-report']: screen(books, { title: 'Books Stock Report', readOnly: true }),
  [LM + 'library-dashboard']: screen(issues, { title: 'Library Dashboard', subtitle: 'Books currently out.', noCreate: true, initialFilters: { status: 'issued' } }),
  [LM + 'book-issue']: screen(issues, { title: 'Book Issue', autoCreate: true }),
  [LM + 'book-issue-list']: screen(issues, { title: 'Book Issue List' }),
  [LM + 'book-return']: screen(issues, { title: 'Book Return', noCreate: true, fixedParams: { status: 'issued' } }),
  [LM + 'pending-books-report']: screen(issues, { title: 'Overdue Books', readOnly: true, fixedParams: { overdue: 'true' } }),
  [LM + 'book-ledger-report']: screen(issues, { title: 'Book Ledger', readOnly: true, filters: [flt.sel('book', 'Book', 'books'), flt.opts('status', 'Status', ISSUE_STATUS), flt.from('issue_date')] }),
  [LM + 'staff-student-ledger-report']: screen(issues, {
    title: 'Staff / Student Ledger', readOnly: true,
    filters: [flt.opts('borrower_type', 'Borrower', BORROWER), flt.sel('student', 'Student', 'students'), flt.sel('employee', 'Staff', 'employees')],
  }),
  [LM + 'fine-charged-report']: screen(issues, { title: 'Fines Charged', readOnly: true, fixedParams: { has_fine: 'true' } }),
  [LM + 'fine-collection-entry']: screen(issues, { title: 'Fine Collection', noCreate: true, fixedParams: { has_fine: 'true', fine_paid: 'false' } }),
  [LM + 'fine-collection-report']: screen(issues, { title: 'Fine Collection Report', readOnly: true, fixedParams: { has_fine: 'true', fine_paid: 'true' } }),
}
