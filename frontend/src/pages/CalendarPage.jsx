import { Link } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import AcademicCalendar from '../components/AcademicCalendar'
import { Button, PageHeader } from '../components/ui'

export default function CalendarPage({ config = {} }) {
  const { can, flatMenus } = useAuth()
  const create = flatMenus.find((m) => m.code === 'school-calendar.create-event')
  return (
    <>
      <PageHeader
        title={config.title || 'Academic Calendar'}
        breadcrumb={config.breadcrumb}
        subtitle="Events, exams, results and holidays for the whole school."
        actions={create && can(create.code, 'add') && (
          <Link to={create.path}><Button icon={Plus}>Add event</Button></Link>
        )}
      />
      <AcademicCalendar />
    </>
  )
}
