import FinancialReport from '../pages/FinancialReport'
import { Badge } from '../components/ui'
import { choices, col, fld, flt, monthStart, screen, today } from './helpers'

const AC = 'accounting-management.'
const RPT = AC + 'acc-report.'

const TYPES = choices([['asset', 'Asset'], ['liability', 'Liability'], ['equity', "Owner's equity"], ['income', 'Income'], ['expense', 'Expense']])
const VTYPES = choices([['cash_payment', 'Cash payment'], ['bank_payment', 'Bank payment'], ['cash_receive', 'Cash receive'], ['bank_receive', 'Bank receive'], ['journal', 'Journal'], ['contra', 'Contra']])
const METHODS = choices([['cash', 'Cash'], ['bank', 'Bank'], ['mobile', 'Mobile banking'], ['card', 'Card']])
const FEE_STATUS = choices([['paid', 'Paid'], ['due', 'Due']])
const FREQ = choices([['monthly', 'Monthly'], ['term', 'Per term'], ['annual', 'Annual'], ['one_time', 'One time']])

const posted = (r) => (r.is_posted ? <Badge tone="green">Posted</Badge> : <Badge tone="amber">Draft</Badge>)

/* ---------------- chart of accounts ---------------- */
const accounts = {
  title: 'Chart of Accounts',
  singular: 'account',
  endpoint: '/accounting/accounts/',
  ordering: 'code',
  defaults: { is_active: true, is_group: false, opening_balance: 0 },
  itemLabel: (r) => `${r.code} ${r.name}`,
  columns: [col.text('code', 'Code', { nowrap: true }), col.text('name', 'Account', { render: (r) => <span className={r.is_group ? 'font-semibold text-slate-900' : ''}>{r.name}</span> }),
    col.choice('account_type', 'Type'), col.label('parent', 'Group'), col.bool('is_group', 'Group?'), col.money('opening_balance', 'Opening', false), col.active()],
  fields: [fld.req('code', 'Code', { colSpan: 1 }), fld.req('name', 'Name', { colSpan: 1 }),
    fld.opts('account_type', 'Type', TYPES, { required: true, colSpan: 1 }), fld.sel('parent', 'Parent group', 'account_groups', { colSpan: 1 }),
    fld.num('opening_balance', 'Opening balance (৳)', { colSpan: 1, nullable: false }), fld.check('is_group', 'This is a group (holds other accounts)', { colSpan: 1 }),
    fld.check('is_cash_or_bank', 'Cash or bank account', { colSpan: 1 }), fld.check('is_active', 'Active', { colSpan: 1 })],
  filters: [flt.opts('account_type', 'Type', TYPES), flt.bool('is_group', 'Group'), flt.sel('parent', 'Group', 'account_groups')],
}

/* ---------------- vouchers ---------------- */
const voucherCols = [
  col.text('voucher_no', 'Voucher', { nowrap: true }), col.date('date'), col.choice('voucher_type', 'Type'),
  col.label('debit_account', 'Debit'), col.label('credit_account', 'Credit'), col.text('paid_to_received_from', 'Party'),
  col.money('amount'), { key: 'is_posted', label: 'Status', render: posted },
]
const voucher = (type, title, extra = {}) => ({
  title,
  singular: 'voucher',
  endpoint: '/accounting/vouchers/',
  modalSize: 'lg',
  fixedParams: type ? { voucher_type: type } : {},
  defaults: () => ({ date: today(), ...(type ? { voucher_type: type } : {}) }),
  itemLabel: (r) => r.voucher_no,
  canEdit: (r) => !r.is_posted,
  columns: voucherCols,
  fields: [
    ...(type ? [] : [fld.opts('voucher_type', 'Voucher type', VTYPES, { required: true, colSpan: 1 })]),
    fld.date('date', 'Date', { required: true, colSpan: 1 }),
    fld.sel('debit_account', 'Debit account', 'accounts', { required: true, colSpan: 1 }),
    fld.sel('credit_account', 'Credit account', 'accounts', { required: true, colSpan: 1 }),
    fld.num('amount', 'Amount (৳)', { required: true, colSpan: 1 }),
    fld.text('paid_to_received_from', type?.includes('receive') ? 'Received from' : 'Paid to', { colSpan: 1 }),
    fld.text('reference', 'Reference / cheque no.', { colSpan: 1 }),
    fld.area('narration', 'Narration'),
  ],
  filters: [
    ...(type ? [] : [flt.opts('voucher_type', 'Type', VTYPES)]),
    flt.bool('is_posted', 'Posted'), flt.sel('debit_account', 'Debit', 'accounts'), flt.sel('credit_account', 'Credit', 'accounts'), flt.from('date'), flt.to('date'),
  ],
  rowActions: [
    { name: 'post', label: 'Post', tone: 'green', show: (r) => !r.is_posted },
    { name: 'unpost', label: 'Unpost', tone: 'amber', show: (r) => r.is_posted, confirm: 'Unpost this voucher? It will no longer count in reports.' },
  ],
  ...extra,
})

/* ---------------- fees ---------------- */
const feeCollection = {
  singular: 'fee entry',
  endpoint: '/accounting/fee-collections/',
  modalSize: 'lg',
  defaults: () => ({ month: monthStart(), status: 'paid', method: 'cash', paid_on: today(), discount: 0 }),
  itemLabel: (r) => r.receipt_no,
  columns: [col.text('receipt_no', 'Receipt', { nowrap: true }), col.label('student', 'Student'), col.label('fee_head', 'Fee head'), col.date('month', 'Month'),
    col.money('amount'), col.money('discount', 'Discount'), col.choice('method', 'Method'), col.date('paid_on', 'Paid on'), col.status()],
  fields: [fld.sel('student', 'Student', 'students', { required: true }), fld.sel('fee_head', 'Fee head', 'lk.fee_head', { required: true, colSpan: 1 }),
    fld.date('month', 'Billing month', { required: true, colSpan: 1 }), fld.num('amount', 'Amount (৳)', { required: true, colSpan: 1 }),
    fld.num('discount', 'Discount (৳)', { colSpan: 1, nullable: false }), fld.opts('status', 'Status', FEE_STATUS, { colSpan: 1 }),
    fld.opts('method', 'Payment method', METHODS, { colSpan: 1 }), fld.date('paid_on', 'Paid on', { colSpan: 1 }),
    fld.text('transaction_ref', 'Transaction ref.', { colSpan: 1 }), fld.text('remarks', 'Remarks')],
  filters: [flt.opts('status', 'Status', FEE_STATUS), flt.sel('fee_head', 'Fee head', 'lk.fee_head'), flt.sel('student__school_class', 'Class', 'classes'),
    flt.opts('method', 'Method', METHODS), flt.from('month', 'Month from'), flt.to('month', 'Month to')],
  rowActions: [{ name: 'mark_paid', label: 'Mark paid', tone: 'green', show: (r) => r.status === 'due' }],
}

const budget = {
  singular: 'budget line',
  endpoint: '/accounting/budgets/',
  columns: [col.label('session', 'Session'), col.label('account', 'Account'), col.money('amount', 'Budget'), col.text('remarks', 'Remarks')],
  fields: [fld.sel('session', 'Session', 'sessions', { required: true, colSpan: 1 }), fld.sel('account', 'Account', 'accounts', { required: true, colSpan: 1 }),
    fld.num('amount', 'Budget amount (৳)', { required: true }), fld.text('remarks', 'Remarks')],
  filters: [flt.sel('session', 'Session', 'sessions'), flt.opts('account__account_type', 'Type', TYPES)],
}

export default {
  [AC + 'chart-of-accounts']: accounts,
  [AC + 'chart-of-accounts-tree']: screen(accounts, { title: 'Chart of Accounts (by group)', ordering: 'code', readOnly: true }),
  [RPT + 'group-details']: screen(accounts, { title: 'Account Groups', fixedParams: { is_group: 'true' }, readOnly: true }),

  [AC + 'payment-voucher.cash-payment-create']: voucher('cash_payment', 'Cash Payment', { autoCreate: true }),
  [AC + 'payment-voucher.cash-payment-list']: voucher('cash_payment', 'Cash Payment Vouchers'),
  [AC + 'payment-voucher.bank-payment-create']: voucher('bank_payment', 'Bank Payment', { autoCreate: true }),
  [AC + 'payment-voucher.bank-payment-list']: voucher('bank_payment', 'Bank Payment Vouchers'),
  [AC + 'receive-voucher.cash-receive-create']: voucher('cash_receive', 'Cash Receive', { autoCreate: true }),
  [AC + 'receive-voucher.cash-receive-list']: voucher('cash_receive', 'Cash Receive Vouchers'),
  [AC + 'receive-voucher.cash-receive-bulk']: voucher('cash_receive', 'Cash Receive (Bulk)'),
  [AC + 'receive-voucher.bank-receive-create']: voucher('bank_receive', 'Bank Receive', { autoCreate: true }),
  [AC + 'receive-voucher.bank-receive-list']: voucher('bank_receive', 'Bank Receive Vouchers'),
  [AC + 'receive-voucher.bank-receive-bulk']: voucher('bank_receive', 'Bank Receive (Bulk)'),
  [AC + 'journal-voucher.create-journal-voucher']: voucher('journal', 'Journal Voucher', { autoCreate: true }),
  [AC + 'journal-voucher.journal-voucher-list']: voucher('journal', 'Journal Vouchers'),
  [AC + 'journal-voucher.provision-bulkjv']: voucher('journal', 'Provision (Journal)'),
  [AC + 'contra-voucher']: voucher('contra', 'Contra Vouchers', { subtitle: 'Transfers between cash and bank accounts.' }),
  [AC + 'post-voucher']: voucher(null, 'Post Vouchers', { noCreate: true, fixedParams: { is_posted: 'false' }, subtitle: 'Draft vouchers waiting to be posted.' }),
  [AC + 'unpost-voucher']: voucher(null, 'Unpost Vouchers', { noCreate: true, fixedParams: { is_posted: 'true' } }),
  [AC + 'accounts-dashboard']: voucher(null, 'Accounts Dashboard', { readOnly: true, subtitle: 'Latest vouchers. Open a report from Acc Report for totals.' }),
  [RPT + 'show-voucher']: voucher(null, 'Show Voucher', { readOnly: true }),
  [RPT + 'accounts-transaction']: voucher(null, 'Accounts Transactions', { readOnly: true, fixedParams: { is_posted: 'true' } }),
  [RPT + 'ledger-details']: voucher(null, 'Ledger Details', { readOnly: true, fixedParams: { is_posted: 'true' }, subtitle: 'Pick an account in Debit or Credit to see its ledger lines.' }),
  [RPT + 'receive-and-payment']: voucher(null, 'Receive & Payment', { readOnly: true, fixedParams: { is_posted: 'true', voucher_type__in: 'cash_payment,bank_payment,cash_receive,bank_receive' } }),

  [RPT + 'trial-balance']: { component: FinancialReport, kind: 'trial-balance', title: 'Trial Balance' },
  [RPT + 'income-statement']: { component: FinancialReport, kind: 'income-statement', title: 'Income Statement' },
  [RPT + 'balance-sheet']: { component: FinancialReport, kind: 'balance-sheet', title: 'Balance Sheet' },

  [AC + 'budget.budget-entry']: screen(budget, { title: 'Budget Entry', autoCreate: true }),
  [AC + 'budget.budget-list']: screen(budget, { title: 'Budget List' }),
  [AC + 'budget.budget-report']: screen(budget, { title: 'Budget Report', readOnly: true }),

  [AC + 'student-resource.student-resource-create']: screen(feeCollection, { title: 'Collect Student Fee', autoCreate: true }),
  [AC + 'student-resource.student-resource-list']: screen(feeCollection, { title: 'Student Fee List' }),
  [AC + 'student-resource.student-resource-report']: screen(feeCollection, { title: 'Student Fee Report', readOnly: true }),
  [RPT + 'student-collection-report']: screen(feeCollection, { title: 'Student Collection Report', readOnly: true, fixedParams: { status: 'paid' } }),
  [RPT + 'student-provision-report']: screen(feeCollection, { title: 'Student Provision Report', readOnly: true }),
  [RPT + 'outstanding-balance-report']: screen(feeCollection, { title: 'Outstanding Fees', readOnly: true, fixedParams: { status: 'due' } }),
  'email-notification.payment-due-list': screen(feeCollection, { title: 'Payment Due List', noCreate: true, fixedParams: { status: 'due' } }),

  'basic-settings.fees-structure': {
    title: 'Fees Structure', singular: 'fee', endpoint: '/accounting/fee-structures/', defaults: { frequency: 'monthly', is_active: true },
    columns: [col.label('session', 'Session'), col.label('school_class', 'Class'), col.label('fee_head', 'Fee head'), col.money('amount', 'Amount', false), col.choice('frequency', 'Frequency'), col.active()],
    fields: [fld.sel('session', 'Session', 'sessions', { required: true, colSpan: 1 }), fld.sel('school_class', 'Class', 'classes', { required: true, colSpan: 1 }),
      fld.sel('fee_head', 'Fee head', 'lk.fee_head', { required: true, colSpan: 1 }), fld.num('amount', 'Amount (৳)', { required: true, colSpan: 1 }),
      fld.opts('frequency', 'Frequency', FREQ, { colSpan: 1 }), fld.check('is_active', 'Active', { colSpan: 1 })],
    filters: [flt.sel('session', 'Session', 'sessions'), flt.sel('school_class', 'Class', 'classes'), flt.sel('fee_head', 'Fee head', 'lk.fee_head')],
  },
  'basic-settings.payment-schedule': {
    title: 'Payment Schedule', singular: 'schedule', endpoint: '/accounting/payment-schedules/', ordering: 'due_date', defaults: { late_fine: 0 },
    columns: [col.label('session', 'Session'), col.text('title', 'Title'), col.label('fee_head', 'Fee head'), col.date('due_date', 'Due'), col.money('late_fine', 'Late fine', false)],
    fields: [fld.sel('session', 'Session', 'sessions', { required: true, colSpan: 1 }), fld.req('title', 'Title', { colSpan: 1 }),
      fld.sel('fee_head', 'Fee head', 'lk.fee_head', { colSpan: 1 }), fld.date('due_date', 'Due date', { required: true, colSpan: 1 }),
      fld.num('late_fine', 'Late fine (৳)', { colSpan: 1, nullable: false }), fld.text('remarks', 'Remarks')],
    filters: [flt.sel('session', 'Session', 'sessions'), flt.from('due_date')],
  },
}
