
import { useState } from 'react'
import Sidebar from './components/Sidebar'
import DashboardPage from './pages/DashboardPage'
import SchedulePage from './pages/SchedulePage'
import ScheduleManagementPage from './pages/ScheduleManagementPage'
import RosterPage from './pages/RosterPage'
import AttendancePage from './pages/AttendancePage'
import ReportsPage from './pages/ReportsPage'
import LoginPage from './pages/LoginPage'
import UserManagementPage from './pages/UserManagementPage'
import {
  rolePermissions,
  type Permission,
  type StageHubUser
} from './types/permissions'
import type { ScheduledRehearsal } from './types/rehearsal'
import { initialRoster } from './data/rosterData'
import type { RosterMember } from './types/roster'
import './App.css'

const initialUsers: StageHubUser[] = [
  {
    id: '1',
    name: 'Demo Administrator',
    email: 'admin@stagehub.com',
    role: 'Administrator',
    permissions: [...rolePermissions.Administrator]
  },
  {
    id: '2',
    name: 'Test Performer',
    email: 'performer@stagehub.com',
    role: 'Performer',
    permissions: [...rolePermissions.Performer]
  },
  {
    id: '3',
    name: 'Test Stage Manager',
    email: 'manager@stagehub.com',
    role: 'Stage Manager',
    permissions: [...rolePermissions['Stage Manager']]
  }
]

const pagePermissions: Record<string, Permission> = {
  Dashboard: 'dashboard.view',
  Schedule: 'schedule.view',
  'Schedule Management': 'schedule.edit',
  Roster: 'roster.view',
  Attendance: 'attendance.view',
  Reports: 'reports.view',
  'User Management': 'users.manage'
}

function loadUsers(): StageHubUser[] {
  try {
    const saved = localStorage.getItem('stagehub-demo-users')

    if (saved) {
      const parsed: unknown = JSON.parse(saved)

      if (
        Array.isArray(parsed) &&
        parsed.length === initialUsers.length &&
        parsed.every(
          user =>
            user &&
            typeof user.id === 'string' &&
            typeof user.email === 'string' &&
            Array.isArray(user.permissions)
        )
      ) {
        return parsed as StageHubUser[]
      }
    }
  } catch {
    console.warn('Could not load saved demo users.')
  }

  return initialUsers
}

function loadRehearsals(): ScheduledRehearsal[] {
  try {
    const saved = localStorage.getItem('stagehub-rehearsals')

    if (saved) {
      const parsed: unknown = JSON.parse(saved)

      if (Array.isArray(parsed)) {
        return parsed as ScheduledRehearsal[]
      }
    }
  } catch {
    console.warn('Could not load saved rehearsals.')
  }

  return []
}

function loadRoster(): RosterMember[] {
  try {
    const save = localStorage.getItem('stagehub-roster')

    if (save) {
      const parsed: unknown = JSON.parse(save)

      if (Array.isArray(parsed)) {
        return parsed as RosterMember[]
      }
    }
  } catch {
    console.warn('Could not load saved roster.')
  }
  return initialRoster
}

function App() {
  const [users, setUsers] = useState<StageHubUser[]>(loadUsers)
  const [currentUserId, setCurrentUserId] = useState<string | null>(null)
  const [currentPage, setCurrentPage] = useState('Dashboard')
  const [roster, setRoster] = useState<RosterMember[]>(loadRoster)

  const [rehearsals, setRehearsals] = useState<ScheduledRehearsal[]>(
    loadRehearsals
  )

  const currentUser = users.find(user => user.id === currentUserId)

  function updateRoster(updateRoster: RosterMember[]) {
    setRoster(updateRoster)
    localStorage.setItem(
      'stagehub-roster',
      JSON.stringify(updateRoster)
    )
  }

  function updateUsers(updatedUsers: StageHubUser[]) {
    setUsers(updatedUsers)

    localStorage.setItem(
      'stagehub-demo-users',
      JSON.stringify(updatedUsers)
    )
  }

  function addRehearsal(rehearsal: ScheduledRehearsal) {
    const updated = [...rehearsals, rehearsal]

    setRehearsals(updated)

    localStorage.setItem(
      'stagehub-rehearsals',
      JSON.stringify(updated)
    )
  }

  function updateRehearsal(updatedRehearsal: ScheduledRehearsal) {
    const updated = rehearsals.map(rehearsal =>
      rehearsal.id === updatedRehearsal.id
        ? updatedRehearsal
        : rehearsal
    )

    setRehearsals(updated)

    localStorage.setItem(
      'stagehub-rehearsals',
      JSON.stringify(updated)
    )
  }

  function deleteRehearsal(rehearsalId: string) {
    const updated = rehearsals.filter(
      rehearsal => rehearsal.id !== rehearsalId
    )

    setRehearsals(updated)

    localStorage.setItem(
      'stagehub-rehearsals',
      JSON.stringify(updated)
    )
  }

  function handleLogin(email: string, password: string) {
    const normalizedEmail = email.trim().toLowerCase()

    const accountEmail =
      normalizedEmail === 'demo@stagehub.com'
        ? 'admin@stagehub.com'
        : normalizedEmail

    const user = users.find(
      account => account.email.toLowerCase() === accountEmail
    )

    if (user && password === 'demo123') {
      setCurrentUserId(user.id)

      const firstAllowedPage =
        Object.keys(pagePermissions).find(page =>
          user.permissions.includes(pagePermissions[page])
        ) ?? 'Dashboard'

      setCurrentPage(firstAllowedPage)
    } else {
      alert('Invalid demo credentials')
    }
  }

  function handleLogout() {
    setCurrentUserId(null)
    setCurrentPage('Dashboard')
  }

  function handlePageChange(page: string) {
    if (
      currentUser &&
      pagePermissions[page] &&
      currentUser.permissions.includes(pagePermissions[page])
    ) {
      setCurrentPage(page)
    }
  }

  if (!currentUser) {
    return <LoginPage onLogin={handleLogin} />
  }

  const allowedPages = Object.keys(pagePermissions).filter(page =>
    currentUser.permissions.includes(pagePermissions[page])
  )

  const visiblePage = allowedPages.includes(currentPage)
    ? currentPage
    : allowedPages[0]

  return (
    <div className="app-layout">
      <Sidebar
        currentPage={visiblePage ?? ''}
        onPageChange={handlePageChange}
        onLogout={handleLogout}
        currentUser={currentUser}
        allowedPages={allowedPages}
      />

      <main className="main-content">
        {visiblePage === 'Dashboard' ? (
          <DashboardPage />
        ) : visiblePage === 'Schedule' ? (
          <SchedulePage rehearsals={rehearsals} />
        ) : visiblePage === 'Schedule Management' ? (
          <ScheduleManagementPage
            rehearsals={rehearsals}
            roster={roster}
            onAddRehearsal={addRehearsal}
            onUpdateRehearsal={updateRehearsal}
            onDeleteRehearsal={deleteRehearsal}
          />
        ) : visiblePage === 'Roster' ? (
          <RosterPage 
            roster={roster}
            onRosterChange={updateRoster}
            canEdit={currentUser.permissions.includes('roster.edit')}
          />
        ) : visiblePage === 'Attendance' ? (
          <AttendancePage />
        ) : visiblePage === 'Reports' ? (
          <ReportsPage />
        ) : visiblePage === 'User Management' ? (
          <UserManagementPage
            users={users}
            onUsersChange={updateUsers}
          />
        ) : (
          <h1>No pages are available for this account.</h1>
        )}
      </main>
    </div>
  )
}

export default App
