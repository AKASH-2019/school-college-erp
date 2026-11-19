import { col, fld } from './helpers'

/** Simple master lists stored in the shared LookupItem table. */
const lookupScreen = (category, title, singular, extra = {}) => ({
  title,
  singular,
  endpoint: '/lookups/',
  fixedParams: { category },
  defaults: { is_active: true, order: 0 },
  columns: [
    col.text('name', 'Name', { render: (r) => <span className="font-medium text-slate-800">{r.name}</span> }),
    col.text('code', 'Code', { nowrap: true }),
    ...(extra.parent ? [col.label('parent', extra.parent)] : []),
    col.text('description', 'Description'),
    col.num('order', 'Order'),
    col.active(),
  ],
  fields: [
    fld.req('name', 'Name', { colSpan: 1 }),
    fld.text('code', 'Code', { colSpan: 1 }),
    ...(extra.parent ? [fld.sel('parent', extra.parent, `lk.${category}`, { hint: 'Leave empty for a top-level entry' })] : []),
    fld.text('description', 'Description'),
    fld.num('order', 'Display order', { colSpan: 1, nullable: false }),
    fld.check('is_active', 'Active', { colSpan: 1 }),
  ],
  filters: extra.parent ? [{ name: 'parent', label: extra.parent, lookup: `lk.${category}` }] : [],
  ...extra.over,
})

const designation = lookupScreen('designation', 'Designations', 'designation')
const hrSection = lookupScreen('hr_section', 'HR Sections', 'section')
const district = lookupScreen('district', 'Districts', 'district')
const misc = lookupScreen('hr_misc', 'HR Misc. Entries', 'entry')

export default {
  'hr-settings.designation.create-designation': { ...designation, autoCreate: true },
  'hr-settings.designation.designation-list': designation,
  'hr-settings.section.create-section': { ...hrSection, autoCreate: true },
  'hr-settings.section.section-list': hrSection,
  'hr-settings.district.create-district': { ...district, autoCreate: true },
  'hr-settings.district.district-list': district,
  'hr-settings.misc-entry.create-misc': { ...misc, autoCreate: true },
  'hr-settings.misc-entry.misc-list': misc,
  'hr-settings.employment-status': lookupScreen('employment_status', 'Employment Status', 'status'),
  'hr-settings.bank': lookupScreen('bank', 'Banks', 'bank'),
  'hr-settings.hr-department': lookupScreen('department', 'HR Departments', 'department'),

  'inventory-management.category-subcategory': lookupScreen('item_category', 'Item Categories & Sub-categories', 'category', { parent: 'Parent category' }),
  'inventory-management.unit': lookupScreen('unit', 'Units', 'unit'),
  'inventory-management.brand': lookupScreen('brand', 'Brands', 'brand'),
  'inventory-management.store': lookupScreen('store', 'Stores', 'store'),
  'inventory-management.store-department': lookupScreen('store_department', 'Store Departments', 'department'),
  'inventory-management.store-rack': lookupScreen('store_rack', 'Store Racks', 'rack'),
  'inventory-management.cost-center': lookupScreen('cost_center', 'Cost Centers', 'cost center'),

  'basic-settings.miscellaneous-data': lookupScreen('misc', 'Miscellaneous Data', 'entry'),
  'basic-settings.division': lookupScreen('division', 'Divisions / Groups', 'division'),
  'basic-settings.teacher-label': lookupScreen('teacher_label', 'Teacher Labels', 'label'),
  'basic-settings.comment-bank-category': lookupScreen('comment_category', 'Comment Bank Categories', 'category'),
  'basic-settings.communication-type': lookupScreen('communication_type', 'Communication Types', 'type'),

  'activity-management.activity-category': lookupScreen('activity_category', 'Activity Categories', 'category'),
}

export { lookupScreen }
