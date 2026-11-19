import { Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { useAuth } from './auth/AuthContext'
import AppLayout from './components/layout/AppLayout'
import { FullPageSpinner } from './components/ui'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import AccountPage from './pages/AccountPage'
import { ComingSoonPage, ForbiddenPage, NotFoundPage } from './pages/StatusPages'
import { ClassesPage, SectionsPage, SessionsPage, SubjectTypesPage, SubjectsPage } from './pages/settings'
import UsersPage from './pages/admin/UsersPage'
import RolesPage from './pages/admin/RolesPage'
import MenuPermissionsPage from './pages/admin/MenuPermissionsPage'
import MenusPage from './pages/admin/MenusPage'
import ResourcePage from './pages/ResourcePage'
import CalendarPage from './pages/CalendarPage'

function RequireAuth() {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <FullPageSpinner />
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />
  return <Outlet />
}

/**
 * Opens a page only if the current path belongs to a menu the user can view.
 * Menu paths come from the backend, so permissions are set in one place.
 */
function MenuGuard({ children }) {
  const { pathname } = useLocation()
  const { menuByPath } = useAuth()
  return menuByPath(pathname) ? children : <ForbiddenPage />
}

const guard = (el) => <MenuGuard>{el}</MenuGuard>

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="account" element={<AccountPage />} />

          {/* Basic Settings */}
          <Route path="settings/sessions" element={guard(<SessionsPage />)} />
          <Route path="settings/classes" element={guard(<ClassesPage />)} />
          <Route path="settings/sections" element={guard(<SectionsPage />)} />
          <Route path="settings/subject-types" element={guard(<SubjectTypesPage />)} />
          <Route path="settings/subjects" element={guard(<SubjectsPage />)} />

          {/* Master Settings */}
          <Route path="users" element={guard(<UsersPage />)} />
          <Route path="users/new" element={guard(<UsersPage create />)} />
          <Route path="roles" element={guard(<RolesPage />)} />
          <Route path="permissions" element={guard(<MenuPermissionsPage />)} />
          <Route path="menus" element={guard(<MenusPage />)} />

          {/* Student / parent portal */}
          <Route path="portal/profile" element={guard(<AccountPage />)} />
          <Route path="portal/calendar" element={guard(<CalendarPage />)} />
          <Route path="portal/*" element={guard(<ComingSoonPage />)} />

          {/* Every other ERP screen: looked up in src/screens by its menu code */}
          <Route path="m/*" element={guard(<ResourcePage />)} />

          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Route>
    </Routes>
  )
}
