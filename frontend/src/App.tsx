import { useEffect, useState } from 'react'
import Sidebar from './components/Sidebar'
import DashboardPage from './pages/DashboardPage'
import SchedulePage from './pages/SchedulePage'
import ScheduleManagementPage from './pages/ScheduleManagementPage'
import RosterPage from './pages/RosterPage'
import AttendancePage from './pages/AttendancePage'
import ReportsPage from './pages/ReportsPage'
import RemindersPage from './pages/RemindersPage'
import ConflictsPage from './pages/ConflictsPage'
import ScenesAndSlotsPage from './pages/ScenesAndSlotsPage'
import LoginPage from './pages/LoginPage'
import RegisterPage, {
  type RegistrationData
} from './pages/RegisterPage'
import UserManagementPage from './pages/UserManagementPage'
import { api, login } from './api'
import type { NewUser } from './components/AddUserForm'
import type { Permission, StageHubUser } from './types/permissions'
import type { ScheduledRehearsal } from './types/rehearsal'
import type { RosterEligibleMember, RosterMember } from './types/roster'
import type {
  ConflictDetail,
  ConflictInput,
  RehearsalSlot,
  RehearsalSlotInput,
  SceneInput
} from './types/scheduling'
import type {
  PerformerConflict,
  RehearsalScene
} from './data/rehearsalData'
import './App.css'

const pagePermissions: Record<string, Permission> = {
  Dashboard: 'dashboard.view',
  Schedule: 'schedule.view',
  'Schedule Management': 'schedule.edit',
  'Scenes & Slots': 'schedule.edit',
  Conflicts: 'schedule.view',
  Roster: 'roster.view',
  Attendance: 'attendance.view',
  Reports: 'reports.view',
  Reminders: 'schedule.edit',
  'User Management': 'users.manage'
}

type Session = {
  user: StageHubUser
  scenes: RehearsalScene[]
  conflicts: PerformerConflict[]
  conflictDetails: ConflictDetail[]
  slots: RehearsalSlot[]
  members: RosterEligibleMember[]
  roster: RosterMember[]
  rehearsals: ScheduledRehearsal[]
  users: StageHubUser[]
}

async function loadSession(): Promise<Session> {
  const user = await api<StageHubUser>('/me')

  const can = (permission: Permission) =>
    user.permissions.includes(permission)

  const [scenes, conflicts, conflictDetails, slots, members, roster, rehearsals, users] =
    await Promise.all([
      can('schedule.view') ? api<RehearsalScene[]>('/scenes') : [],
      can('schedule.view') ? api<PerformerConflict[]>('/conflicts') : [],
      can('schedule.view') ? api<ConflictDetail[]>('/conflicts/detail') : [],
      can('schedule.view') ? api<RehearsalSlot[]>('/slots') : [],
      can('schedule.edit') || can('roster.edit')
        ? api<RosterEligibleMember[]>('/roster/members')
        : [],
      can('roster.view') ? api<RosterMember[]>('/roster') : [],
      can('schedule.view')
        ? api<ScheduledRehearsal[]>('/rehearsals')
        : [],
      can('users.manage')
        ? api<StageHubUser[]>('/users')
        : []
    ])

  return { user, scenes, conflicts, conflictDetails, slots, members, roster, rehearsals, users }
}

function showError(error: unknown) {
  alert(
    error instanceof Error
      ? error.message
      : 'Something went wrong.'
  )
}

function App() {
  const [session, setSession] = useState<Session | null>(null)
  const [checking, setChecking] = useState(true)
  const [currentPage, setCurrentPage] = useState(
  () => sessionStorage.getItem('stagehub.currentPage') || 'Dashboard'
)

useEffect(() => {
  sessionStorage.setItem('stagehub.currentPage', currentPage)
}, [currentPage])

  const [authPage, setAuthPage] =
    useState<'login' | 'register'>('login')

  useEffect(() => {
    loadSession()
      .then(setSession, () => {})
      .finally(() => setChecking(false))
  }, [])

  // Save changes and reload the current session.
  async function save(change: () => Promise<unknown>) {
    try {
      await change()
      setSession(await loadSession())
      return true
    } catch (error) {
      showError(error)
      return false
    }
  }

  function updateRoster(roster: RosterMember[]) {
    return save(() => api('/roster', 'PUT', roster))
  }

  function addRehearsal(rehearsal: ScheduledRehearsal) {
    return save(() =>
      api('/rehearsals', 'POST', rehearsal)
    )
  }

  function updateRehearsal(rehearsal: ScheduledRehearsal) {
    return save(() =>
      api(`/rehearsals/${rehearsal.id}`, 'PUT', rehearsal)
    )
  }

  function deleteRehearsal(rehearsalId: string) {
    return save(() =>
      api(`/rehearsals/${rehearsalId}`, 'DELETE')
    )
  }

  function addConflict(conflict: ConflictInput) {
    return save(() => api('/conflicts', 'POST', conflict))
  }

  function updateConflict(id: string, conflict: ConflictInput) {
    return save(() => api(`/conflicts/${id}`, 'PUT', conflict))
  }

  function deleteConflict(id: string) {
    return save(() => api(`/conflicts/${id}`, 'DELETE'))
  }

  function addScene(scene: SceneInput) {
    return save(() => api('/scenes', 'POST', scene))
  }

  function updateScene(sceneUuid: string, scene: SceneInput) {
    return save(() => api(`/scenes/${sceneUuid}`, 'PUT', scene))
  }

  function deleteScene(sceneUuid: string) {
    return save(() => api(`/scenes/${sceneUuid}`, 'DELETE'))
  }

  function addSlot(slot: RehearsalSlotInput) {
    return save(() => api('/slots', 'POST', slot))
  }

  function updateSlot(slotId: string, slot: RehearsalSlotInput) {
    return save(() => api(`/slots/${slotId}`, 'PUT', slot))
  }

  function deleteSlot(slotId: string) {
    return save(() => api(`/slots/${slotId}`, 'DELETE'))
  }

  async function generateSchedule(): Promise<boolean> {
    try {
      const result = await api<{
        partial: boolean
        unscheduled_scenes: string[]
      }>('/schedule/generate', 'POST')

      setSession(await loadSession())

      if (result.partial) {
        alert(
          `Partial schedule created. Unscheduled scenes: ${result.unscheduled_scenes.join(', ')}`
        )
      } else {
        alert('Schedule generated successfully!')
      }

      return true
    } catch (error) {
      showError(error)
      return false
    }
  }

  async function clearSolverSchedule(): Promise<boolean> {
    try {
      const result = await api<{
        deleted: number
        protected: number
      }>('/schedule/solver', 'DELETE')

      setSession(await loadSession())

      if (result.protected > 0) {
        alert(
          `Cleared ${result.deleted} solver rehearsal(s). Kept ${result.protected} rehearsal(s) with recorded attendance or reports.`
        )
      } else {
        alert(
          `Cleared ${result.deleted} solver rehearsal(s).`
        )
      }

      return true
    } catch (error) {
      showError(error)
      return false
    }
  }

  function createUser(user: NewUser) {
    return save(() =>
      api('/users', 'POST', user)
    )
  }

  function removeUser(userId: string) {
    return save(() =>
      api(`/users/${userId}`, 'DELETE')
    )
  }

  async function refreshSession() {
    setSession(await loadSession())
  }

  function updateUsers(updatedUsers: StageHubUser[]) {
    const before = new Map(
      (session?.users ?? []).map(user => [
        user.id,
        JSON.stringify(user)
      ])
    )

    return save(async () => {
      for (const user of updatedUsers) {
        if (before.get(user.id) !== JSON.stringify(user)) {
          await api(`/users/${user.id}`, 'PATCH', {
            role: user.role,
            permissions: user.permissions
          })
        }
      }
    })
  }

  async function handleRegister(data: RegistrationData) {
    await api<{
      message: string
      account_status: string
    }>('/auth/register', 'POST', data)
  }

  async function handleLogin(
    email: string,
    password: string
  ) {
    await login(email.trim().toLowerCase(), password)

    const next = await loadSession()

    setSession(next)
    setAuthPage('login')

    const firstAllowedPage =
      Object.keys(pagePermissions).find(page =>
        next.user.permissions.includes(
          pagePermissions[page]
        )
      ) ?? 'Dashboard'

    setCurrentPage(firstAllowedPage)
  }


  async function handleLogout() {
    await api('/auth/logout', 'POST').catch(() => {})

    setSession(null)
    setCurrentPage('Dashboard')
    setAuthPage('login')
  }

 if (checking) {
  return (
    <div className="session-loading">
      <div className="session-loading-brand">
        ISU THEATRE
      </div>

      <h1>Stage Hub</h1>

      <div
        className="session-loading-spinner"
        aria-hidden="true"
      />

      <p role="status">Loading your workspace…</p>
    </div>
  )
}

  if (!session) {
    if (authPage === 'register') {
      return (
        <RegisterPage
          onRegister={handleRegister}
          onBack={() => setAuthPage('login')}
        />
      )
    }

    return (
      <LoginPage
        onLogin={handleLogin}
        onRegister={() => setAuthPage('register')}
      />
    )
  }

  const {
    user: currentUser,
    scenes,
    conflicts,
    conflictDetails,
    slots,
    members,
    roster,
    rehearsals,
    users
  } = session

  function handlePageChange(page: string) {
    if (
      pagePermissions[page] &&
      currentUser.permissions.includes(
        pagePermissions[page]
      )
    ) {
      setCurrentPage(page)
    }
  }

  const allowedPages = Object.keys(pagePermissions).filter(
    page =>
      currentUser.permissions.includes(
        pagePermissions[page]
      )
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
          <DashboardPage
            rehearsalScenes={scenes}
            performerConflicts={conflicts}
            rehearsals={rehearsals}
            roster={roster}
            currentUser={currentUser}
            allowedPages={allowedPages}
            onPageChange={handlePageChange}
          />
        ) : visiblePage === 'Schedule' ? (
          <SchedulePage
            rehearsals={rehearsals}
          />
        ) : visiblePage === 'Schedule Management' ? (
          <ScheduleManagementPage
            rehearsals={rehearsals}
            roster={roster}
            rehearsalScenes={scenes}
            performerConflicts={conflicts}
            slots={slots}
            onAddRehearsal={addRehearsal}
            onUpdateRehearsal={updateRehearsal}
            onDeleteRehearsal={deleteRehearsal}
            onGenerateSchedule={generateSchedule}
            onClearSolverSchedule={clearSolverSchedule}
          />
        ) : visiblePage === 'Scenes & Slots' ? (
          <ScenesAndSlotsPage
            scenes={scenes}
            slots={slots}
            onAddScene={addScene}
            onUpdateScene={updateScene}
            onDeleteScene={deleteScene}
            onAddSlot={addSlot}
            onUpdateSlot={updateSlot}
            onDeleteSlot={deleteSlot}
          />
        ) : visiblePage === 'Conflicts' ? (
          <ConflictsPage
            conflicts={conflictDetails}
            members={members}
            currentUserName={currentUser.name}
            canManageAll={currentUser.permissions.includes('schedule.edit')}
            onAddConflict={addConflict}
            onUpdateConflict={updateConflict}
            onDeleteConflict={deleteConflict}
          />
        ) : visiblePage === 'Roster' ? (
          <RosterPage
            roster={roster}
            rehearsalScenes={scenes}
            onRosterChange={updateRoster}
            canEdit={currentUser.permissions.includes(
              'roster.edit'
            )}
          />
        ) : visiblePage === 'Attendance' ? (
          <AttendancePage
            rehearsals={rehearsals}
            canEdit={currentUser.permissions.includes(
              'attendance.edit'
            )}
          />
        ) : visiblePage === 'Reports' ? (
          <ReportsPage
            rehearsals={rehearsals}
            canCreate={currentUser.permissions.includes(
              'reports.create'
            )}
            canViewAttendance={currentUser.permissions.includes(
              'attendance.view'
            )}
          />
        ) : visiblePage === 'Reminders' ? (
          <RemindersPage
            rehearsals={rehearsals}
          />
        ) : visiblePage === 'User Management' ? (
          <UserManagementPage
            users={users}
            onUsersChange={updateUsers}
            onCreateUser={createUser}
            onRemoveUser={removeUser}
            onRegistrationApproved={refreshSession}
            currentUserId={currentUser.id}
            canCreateUsers={
              currentUser.role === 'Administrator'
            }
            canRemoveUsers={
              currentUser.role === 'Administrator'
            }
          />
        ) : (
          <h1>No pages are available for this account.</h1>
        )}
      </main>
    </div>
  )
}

export default App
