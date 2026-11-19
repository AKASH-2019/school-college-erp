import { Badge } from '../components/ui'
import { choices, col, fld, flt, screen, today } from './helpers'

const IM = 'inventory-management.'
const TXN_STATUS = choices([['draft', 'Draft'], ['approved', 'Approved'], ['posted', 'Posted'], ['cancelled', 'Cancelled']])

/* ---------------- items ---------------- */
const items = {
  singular: 'item',
  endpoint: '/inventory/items/',
  modalSize: 'lg',
  defaults: { is_active: true, reorder_level: 0, unit_price: 0 },
  itemLabel: (r) => `${r.name} (${r.code})`,
  columns: [
    col.text('code', 'Code', { nowrap: true }), col.text('name', 'Item', { render: (r) => <span className="font-medium text-slate-800">{r.name}</span> }),
    col.label('category', 'Category'), col.label('unit', 'Unit'), col.label('brand', 'Brand'), col.label('store', 'Store'),
    col.money('unit_price', 'Unit price', false),
    {
      key: 'stock_on_hand', label: 'In stock', align: 'right',
      render: (r) => {
        const low = Number(r.stock_on_hand) <= Number(r.reorder_level)
        return <span className={low ? 'font-semibold text-rose-600' : ''}>{Number(r.stock_on_hand)}{low && <Badge tone="amber">reorder</Badge>}</span>
      },
    },
    col.active(),
  ],
  fields: [
    fld.req('code', 'Item code', { colSpan: 1 }), fld.req('name', 'Item name', { colSpan: 1 }),
    fld.sel('category', 'Category', 'lk.item_category', { required: true, colSpan: 1 }), fld.sel('unit', 'Unit', 'lk.unit', { required: true, colSpan: 1 }),
    fld.sel('brand', 'Brand', 'lk.brand', { colSpan: 1 }), fld.sel('store', 'Store', 'lk.store', { colSpan: 1 }),
    fld.sel('rack', 'Rack', 'lk.store_rack', { colSpan: 1 }), fld.num('unit_price', 'Unit price (৳)', { colSpan: 1, nullable: false }),
    fld.num('reorder_level', 'Re-order level', { colSpan: 1, nullable: false }), fld.check('is_active', 'Active', { colSpan: 1 }),
    fld.text('description', 'Description'),
  ],
  filters: [flt.sel('category', 'Category', 'lk.item_category'), flt.sel('brand', 'Brand', 'lk.brand'), flt.sel('store', 'Store', 'lk.store'), flt.bool('is_active', 'Active')],
}

/* ---------------- stock transactions ---------------- */
const KIND_LABEL = {
  requisition: 'requisition', po: 'purchase order', grr: 'goods receive', issue: 'issue', return: 'return', sale: 'sale', adjustment: 'adjustment',
}
const txn = (kind, title, extra = {}) => {
  const fields = [
    fld.date('date', 'Date', { required: true, colSpan: 1 }),
    fld.sel('item', 'Item', 'items', { required: true, colSpan: 1 }),
    fld.num('quantity', kind === 'adjustment' ? 'Quantity (+ add / − remove)' : 'Quantity', { required: true, colSpan: 1 }),
    fld.num('rate', 'Rate (৳)', { colSpan: 1, nullable: false }),
  ]
  if (['po', 'grr'].includes(kind)) fields.push(fld.sel('supplier', 'Supplier', 'suppliers', { required: true, colSpan: 1 }))
  if (['grr', 'issue', 'return', 'adjustment'].includes(kind)) fields.push(fld.sel('store', 'Store', 'lk.store', { colSpan: 1 }))
  if (['issue', 'requisition'].includes(kind)) {
    fields.push(fld.sel('store_department', 'Department', 'lk.store_department', { colSpan: 1 }))
    fields.push(fld.sel('cost_center', 'Cost center', 'lk.cost_center', { colSpan: 1 }))
  }
  if (['requisition', 'issue', 'return', 'sale'].includes(kind)) {
    fields.push(fld.text('party', { requisition: 'Requested by', issue: 'Issued to', return: 'Returned by', sale: 'Sold to' }[kind], { colSpan: 1 }))
  }
  fields.push(fld.text('reference', 'Reference', { colSpan: 1 }), fld.text('remarks', 'Remarks'))

  const isDoc = ['requisition', 'po'].includes(kind)
  return {
    title,
    singular: KIND_LABEL[kind] || 'transaction',
    endpoint: '/inventory/stock-transactions/',
    modalSize: 'lg',
    fixedParams: kind ? { kind } : {},
    defaults: () => ({ date: today(), kind, rate: 0 }),
    itemLabel: (r) => r.txn_no,
    canEdit: (r) => r.status === 'draft',
    columns: [
      col.text('txn_no', 'No.', { nowrap: true }), col.date('date'), ...(kind ? [] : [col.choice('kind', 'Type')]),
      col.label('item', 'Item'), col.num('quantity', 'Qty', true), col.money('rate', 'Rate', false), col.money('amount', 'Amount'),
      ...(['po', 'grr'].includes(kind) ? [col.label('supplier', 'Supplier')] : []),
      ...(['issue', 'requisition'].includes(kind) ? [col.label('cost_center', 'Cost center')] : []),
      ...(['issue', 'requisition', 'sale', 'return'].includes(kind) ? [col.text('party', 'Party')] : []),
      col.status(),
    ],
    fields,
    filters: [flt.opts('status', 'Status', TXN_STATUS), flt.sel('item', 'Item', 'items'),
      ...(['po', 'grr'].includes(kind) ? [flt.sel('supplier', 'Supplier', 'suppliers')] : []),
      ...(['issue'].includes(kind) || !kind ? [flt.sel('cost_center', 'Cost center', 'lk.cost_center')] : []),
      flt.from('date'), flt.to('date')],
    rowActions: isDoc
      ? [{ name: 'approve', label: 'Approve', tone: 'green', show: (r) => r.status === 'draft' }, { name: 'cancel', label: 'Cancel', tone: 'red', show: (r) => r.status !== 'cancelled' }]
      : [
          { name: 'post', label: 'Post', tone: 'green', show: (r) => r.status === 'draft' || r.status === 'approved' },
          { name: 'unpost', label: 'Unpost', tone: 'amber', show: (r) => r.status === 'posted', confirm: 'Unpost this line? Stock will be recalculated.' },
        ],
    ...extra,
  }
}

const supplier = {
  singular: 'supplier',
  endpoint: '/inventory/suppliers/',
  defaults: { is_active: true },
  columns: [col.text('name', 'Supplier'), col.text('contact_person', 'Contact'), col.text('phone', 'Phone'), col.text('email', 'Email'), col.active()],
  fields: [fld.req('name', 'Name'), fld.text('contact_person', 'Contact person', { colSpan: 1 }), fld.text('phone', 'Phone', { colSpan: 1 }),
    fld.text('email', 'Email', { type: 'email', colSpan: 1 }), fld.check('is_active', 'Active', { colSpan: 1 }), fld.area('address', 'Address')],
}

const consumption = txn('issue', 'Stock Consumption', { readOnly: true, fixedParams: { kind: 'issue', status: 'posted' } })

export default {
  [IM + 'item.item-entry']: screen(items, { title: 'Item Entry', autoCreate: true }),
  [IM + 'item.item-list']: screen(items, { title: 'Items' }),
  [IM + 'item.item-bulk-entry']: screen(items, { title: 'Item Bulk Entry', subtitle: 'Add items one after another; the form stays quick to reuse.' }),
  [IM + 'inventory-dashboard']: screen(items, { title: 'Inventory Dashboard', readOnly: true, ordering: 'name' }),
  [IM + 'stock-register-report']: screen(items, { title: 'Stock Register', readOnly: true }),
  [IM + 'product-wise-report']: txn(null, 'Product-wise Movement', { readOnly: true, filters: [flt.sel('item', 'Item', 'items'), flt.opts('kind', 'Type', choices(Object.entries(KIND_LABEL))), flt.from('date'), flt.to('date')] }),

  [IM + 'supplier.supplier-entry']: screen(supplier, { title: 'Supplier Entry', autoCreate: true }),
  [IM + 'supplier.supplier-list']: screen(supplier, { title: 'Suppliers' }),

  [IM + 'requisition.requisition-entry']: txn('requisition', 'Requisition Entry', { autoCreate: true }),
  [IM + 'requisition.requisition-list']: txn('requisition', 'Requisitions'),
  [IM + 'purchase-order.po-entry']: txn('po', 'Purchase Order Entry', { autoCreate: true }),
  [IM + 'purchase-order.po-list']: txn('po', 'Purchase Orders'),
  [IM + 'goods-receive.grr-entry']: txn('grr', 'Goods Receive (GRR) Entry', { autoCreate: true }),
  [IM + 'goods-receive.grr-list']: txn('grr', 'Goods Receive List'),
  [IM + 'goods-receive.grr-stock-post']: txn('grr', 'GRR Stock Post', { noCreate: true, initialFilters: { status: 'draft' } }),
  [IM + 'item-issue.issue-entry']: txn('issue', 'Item Issue Entry', { autoCreate: true }),
  [IM + 'item-issue.issue-list']: txn('issue', 'Item Issues'),
  [IM + 'item-issue.issue-stock-post']: txn('issue', 'Issue Stock Post', { noCreate: true, initialFilters: { status: 'draft' } }),
  [IM + 'item-issue.issue-stock-unpost']: txn('issue', 'Issue Stock Unpost', { noCreate: true, initialFilters: { status: 'posted' } }),
  [IM + 'issue-return.return-entry']: txn('return', 'Issue Return Entry', { autoCreate: true }),
  [IM + 'issue-return.return-list']: txn('return', 'Issue Returns'),
  [IM + 'item-sales.sales-entry']: txn('sale', 'Item Sales Entry', { autoCreate: true }),
  [IM + 'item-sales.sales-list']: txn('sale', 'Item Sales'),
  [IM + 'stock-adjustment.adjustment-entry']: txn('adjustment', 'Stock Adjustment Entry', { autoCreate: true }),
  [IM + 'stock-adjustment.adjustment-list']: txn('adjustment', 'Stock Adjustments'),
  [IM + 'stock-adjustment.post-adjustment']: txn('adjustment', 'Post Adjustments', { noCreate: true, initialFilters: { status: 'draft' } }),
  [IM + 'stock-consumption']: consumption,
  [IM + 'cc-wise-stock-consumption']: screen(consumption, { title: 'Cost Center-wise Consumption', ordering: 'cost_center' }),
  [IM + 'consumption-details-report']: screen(consumption, { title: 'Consumption Details' }),
}

