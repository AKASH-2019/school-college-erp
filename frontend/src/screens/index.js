/**
 * Screen registry: menu code -> screen config.
 *
 * Every staff menu whose path starts with /m/... is rendered by ResourcePage,
 * which looks the menu up here. A config is either a CrudPage config
 * (endpoint, columns, fields, filters, ...) or { component: SomePage }.
 * Menus without an entry show the "coming soon" page.
 */
import accounting from './accounting'
import admissions from './admissions'
import campus from './campus'
import hr from './hr'
import inventory from './inventory'
import library from './library'
import lookups from './lookups'
import students from './students'

const SCREENS = Object.fromEntries(
  Object.entries({ ...lookups, ...admissions, ...students, ...hr, ...accounting, ...inventory, ...library, ...campus })
    .filter(([, v]) => v),
)

export default SCREENS
