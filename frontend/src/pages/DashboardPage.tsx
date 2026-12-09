
import type {
  PerformerConflict,
  RehearsalScene
} from '../data/rehearsalData'
import type { ScheduledRehearsal } from '../types/rehearsal'
import type { RosterMember } from '../types/roster'
import type { StageHubUser } from '../types/permissions'
import '../styles/Dashboard.css'

type DashboardPageProps = {
  rehearsalScenes: RehearsalScene[]
  performerConflicts: PerformerConflict[]
  rehearsals: ScheduledRehearsal[]
  roster: RosterMember[]
  currentUser: StageHubUser
  allowedPages: string[]
  onPageChange: (page: string) => void
}

function formatTime(time: string) {
  const [hours, minutes] = time.split(':').map(Number)

  if (!Number.isFinite(hours) || !Number.isFinite(minutes)) {
    return time
  }

  const period = hours >= 12 ? 'PM' : 'AM'
  const displayHour = hours % 12 || 12

  return `${displayHour}:${String(minutes).padStart(2, '0')} ${period}`
}

function getLocalDate() {
  const now = new Date()

  return [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, '0'),
    String(now.getDate()).padStart(2, '0')
  ].join('-')
}

function DashboardPage({
  rehearsalScenes,
  performerConflicts,
  rehearsals,
  roster,
  currentUser,
  allowedPages,
  onPageChange
}: DashboardPageProps) {
  const canAccess = (page: string) =>
    allowedPages.includes(page)

  const canViewRoster = canAccess('Roster')
  const canViewSchedule = canAccess('Schedule')

  const totalPerformers = new Set(
    roster.map(member => member.memberId)
  ).size

  const today = getLocalDate()

  const upcomingRehearsals = rehearsals
    .filter(rehearsal => rehearsal.date >= today)
    .sort((a, b) =>
      `${a.date}T${a.startTime}`.localeCompare(
        `${b.date}T${b.startTime}`
      )
    )

  const todayRehearsals = rehearsals.filter(
    rehearsal => rehearsal.date === today
  )

  const firstName =
    currentUser.name.trim().split(/\s+/)[0] || 'there'

  const statistics = [
    {
      label: 'Cast Members',
      value: totalPerformers,
      description: 'Unique cast members',
      visible: canViewRoster
    },
    {
      label: 'Scenes',
      value: rehearsalScenes.length,
      description: 'Production scenes',
      visible: canViewSchedule
    },
    {
      label: 'Scheduled Rehearsals',
      value: rehearsals.length,
      description: 'Total scheduled sessions',
      visible: canViewSchedule
    },
    {
      label: 'Recorded Conflicts',
      value: performerConflicts.length,
      description: 'Recorded availability conflicts',
      visible: canAccess('Conflicts')
    }
  ].filter(item => item.visible)

  const quickActions = [
    {
      page: 'Schedule',
      title: 'View Schedule',
      description: 'Review upcoming rehearsals',
      symbol: '01'
    },
    {
      page: 'Schedule Management',
      title: 'Manage Schedule',
      description: 'Create and organize rehearsals',
      symbol: '02'
    },
    {
      page: 'Attendance',
      title: 'Attendance',
      description: 'Review performer attendance',
      symbol: '03'
    },
    {
      page: 'Reports',
      title: 'Rehearsal Reports',
      description: 'Review and download reports',
      symbol: '04'
    },
    {
      page: 'Roster',
      title: 'Cast Roster',
      description: 'View performers and characters',
      symbol: '05'
    },
    {
      page: 'Conflicts',
      title: 'Performer Conflicts',
      description: 'Review availability conflicts',
      symbol: '06'
    },
    {
      page: 'User Management',
      title: 'Manage Users',
      description: 'Manage accounts and permissions',
      symbol: '07'
    }
  ].filter(action => canAccess(action.page))

  return (
    <div className="dashboard-page">
      <div className="dashboard-welcome">
        <div>
          <p className="dashboard-eyebrow">
            ISU THEATRE · STAGE HUB
          </p>

          <h1>Welcome back, {firstName}</h1>

          <p className="dashboard-subtitle">
            Your rehearsal management overview.
          </p>
        </div>

        <span className="dashboard-role">
          {currentUser.role}
        </span>
      </div>

      {statistics.length > 0 && (
        <div className="dashboard-cards">
          {statistics.map(item => (
            <div
              key={item.label}
              className="dashboard-card"
            >
              <p className="dashboard-stat-label">
                {item.label}
              </p>

              <strong className="dashboard-stat-value">
                {item.value}
              </strong>

              <span className="dashboard-stat-description">
                {item.description}
              </span>
            </div>
          ))}
        </div>
      )}

      {canViewSchedule && (
        <div className="dashboard-today">
          <div>
            <span className="dashboard-today-label">
              TODAY'S REHEARSALS
            </span>

            <h2>
              {todayRehearsals.length === 0
                ? 'No rehearsals scheduled today'
                : `${todayRehearsals.length} rehearsal${
                    todayRehearsals.length === 1 ? '' : 's'
                  } scheduled today`}
            </h2>

            <p>
              {todayRehearsals.length === 0
                ? 'Review the upcoming schedule to prepare for your next rehearsal.'
                : 'Review rehearsal times, locations, and assigned performers.'}
            </p>
          </div>

          <button
            type="button"
            className="dashboard-today-button"
            onClick={() => onPageChange('Schedule')}
          >
            View Schedule
          </button>
        </div>
      )}

      {canViewSchedule && (
        <section className="dashboard-panel">
          <div className="dashboard-panel-header">
            <div>
              <h2>Upcoming Rehearsals</h2>
              <p>
                Your next scheduled rehearsal sessions.
              </p>
            </div>

            <button
              type="button"
              className="dashboard-text-button"
              onClick={() => onPageChange('Schedule')}
            >
              View All →
            </button>
          </div>

          {upcomingRehearsals.length === 0 ? (
            <div className="dashboard-empty">
              No upcoming rehearsals are scheduled.
            </div>
          ) : (
            <div className="dashboard-rehearsal-list">
              {upcomingRehearsals.slice(0, 4).map(rehearsal => {
                const date = new Date(
                  `${rehearsal.date}T12:00:00`
                )

                return (
                  <div
                    key={rehearsal.id}
                    className="dashboard-rehearsal"
                  >
                    <div className="dashboard-date">
                      <span>
                        {date.toLocaleDateString('en-US', {
                          month: 'short'
                        })}
                      </span>

                      <strong>{date.getDate()}</strong>
                    </div>

                    <div className="dashboard-rehearsal-details">
                      <h3>
                        Act {rehearsal.act} · {rehearsal.scene}
                      </h3>

                      <p>
                        {formatTime(rehearsal.startTime)}
                        {' – '}
                        {formatTime(rehearsal.endTime)}
                      </p>

                      <span>
                        {rehearsal.room || 'Location not assigned'}
                      </span>
                    </div>

                    <button
                      type="button"
                      className="dashboard-text-button"
                      onClick={() => onPageChange('Schedule')}
                      aria-label={`View schedule for ${rehearsal.scene}`}
                    >
                      View →
                    </button>
                  </div>
                )
              })}
            </div>
          )}
        </section>
      )}

      {quickActions.length > 0 && (
        <section className="dashboard-panel">
          <div className="dashboard-panel-header">
            <div>
              <h2>Quick Actions</h2>
              <p>
                Access the tools available to your account.
              </p>
            </div>
          </div>

          <div className="dashboard-actions">
            {quickActions.map(action => (
              <button
                key={action.page}
                type="button"
                className="dashboard-action"
                onClick={() => onPageChange(action.page)}
              >
                <div className="dashboard-action-content">
                  <strong>{action.title}</strong>
                  <span>{action.description}</span>
                </div>

                <span
                  className="dashboard-action-arrow"
                  aria-hidden="true"
                >
                  →
                </span>
              </button>
            ))}
          </div>
        </section>
      )}

      {statistics.length === 0 &&
        quickActions.length === 0 && (
          <div className="dashboard-empty">
            Contact your administrator if you need access
            to additional Stage Hub features.
          </div>
        )}

      <div className="dashboard-footer">
        Stage Hub · Idaho State University Theatre
      </div>
    </div>
  )
}

export default DashboardPage
