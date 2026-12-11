
import { useState } from 'react'
import type { ScheduledRehearsal } from '../types/rehearsal'
import '../styles/Schedule.css'

type SchedulePageProps = {
  rehearsals: ScheduledRehearsal[]
}

function SchedulePage({ rehearsals }: SchedulePageProps) {
  const [search, setSearch] = useState('')
  const [selectedAct, setSelectedAct] = useState('all')
  const [selectedDate, setSelectedDate] = useState('')

  const today = new Date().toLocaleDateString('en-CA')

  const sortedRehearsals = [...rehearsals].sort((a, b) =>
    `${a.date}T${a.startTime}`.localeCompare(
      `${b.date}T${b.startTime}`
    )
  )

  const filteredRehearsals = sortedRehearsals.filter(rehearsal => {
    const query = search.trim().toLowerCase()

    const matchesSearch =
      !query ||
      `Act ${rehearsal.act} ${rehearsal.scene}`
        .toLowerCase()
        .includes(query) ||
      rehearsal.cast.some(member =>
        `${member.character} ${member.performer}`
          .toLowerCase()
          .includes(query)
      )

    const matchesAct =
      selectedAct === 'all' ||
      rehearsal.act.toString() === selectedAct

    const matchesDate =
      !selectedDate || rehearsal.date === selectedDate

    return matchesSearch && matchesAct && matchesDate
  })

  const upcomingRehearsals = rehearsals.filter(
    rehearsal => rehearsal.date >= today
  )

  const uniquePerformers = new Set(
    rehearsals.flatMap(rehearsal =>
      rehearsal.cast.map(member => member.performer)
    )
  )

  const acts = [...new Set(rehearsals.map(r => r.act))]
    .sort((a, b) => a - b)

  function formatDate(date: string) {
    return new Date(`${date}T12:00:00`).toLocaleDateString(
      'en-US',
      {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
        year: 'numeric'
      }
    )
  }

  function formatTime(time: string) {
    const [hours, minutes] = time.split(':').map(Number)

    return new Date(
      2000,
      0,
      1,
      hours,
      minutes
    ).toLocaleTimeString('en-US', {
      hour: 'numeric',
      minute: '2-digit'
    })
  }

  function clearFilters() {
    setSearch('')
    setSelectedAct('all')
    setSelectedDate('')
  }

  return (
    <div className="schedule-page">
      <div className="page-header">
        <div>
          <h1>Rehearsal Schedule</h1>
          <p>
            View upcoming rehearsals, scheduled scenes,
            and required cast members.
          </p>
        </div>
      </div>

      <div className="schedule-stats">
        <div className="schedule-stat-card">
          <span className="schedule-stat-label">
            Total Rehearsals
          </span>
          <strong>{rehearsals.length}</strong>
          <span className="schedule-stat-detail">
            All scheduled rehearsals
          </span>
        </div>

        <div className="schedule-stat-card">
          <span className="schedule-stat-label">
            Upcoming Rehearsals
          </span>
          <strong>{upcomingRehearsals.length}</strong>
          <span className="schedule-stat-detail">
            Today and future dates
          </span>
        </div>

        <div className="schedule-stat-card">
          <span className="schedule-stat-label">
            Cast Members
          </span>
          <strong>{uniquePerformers.size}</strong>
          <span className="schedule-stat-detail">
            Unique scheduled performers
          </span>
        </div>
      </div>

      <div className="schedule-panel">
        <div className="schedule-section-heading">
          <div>
            <h2>Scheduled Rehearsals</h2>
            <p>
              Search or filter the rehearsal schedule.
            </p>
          </div>

          <span className="schedule-result-count">
            {filteredRehearsals.length} result(s)
          </span>
        </div>

        <div className="schedule-filters">
          <div className="schedule-filter-search">
            <label htmlFor="schedule-search">
              Search
            </label>
            <input
              id="schedule-search"
              type="search"
              placeholder="Search scenes or performers..."
              value={search}
              onChange={event => setSearch(event.target.value)}
            />
          </div>

          <div>
            <label htmlFor="schedule-act">
              Act
            </label>
            <select
              id="schedule-act"
              value={selectedAct}
              onChange={event => setSelectedAct(event.target.value)}
            >
              <option value="all">All Acts</option>

              {acts.map(act => (
                <option key={act} value={act}>
                  Act {act}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="schedule-date">
              Date
            </label>
            <input
              id="schedule-date"
              type="date"
              value={selectedDate}
              onChange={event => setSelectedDate(event.target.value)}
            />
          </div>

          <button
            type="button"
            className="schedule-clear-button"
            onClick={clearFilters}
          >
            Clear Filters
          </button>
        </div>

        {filteredRehearsals.length === 0 ? (
          <div className="schedule-empty-state">
            <h3>No rehearsals found</h3>
            <p>
              {rehearsals.length === 0
                ? 'No rehearsals have been scheduled yet.'
                : 'Try changing your search or filters.'}
            </p>
          </div>
        ) : (
          <div className="schedule-rehearsal-list">
            {filteredRehearsals.map(rehearsal => {
              const isPast = rehearsal.date < today

              return (
                <article
                  className="schedule-rehearsal-card"
                  key={rehearsal.id}
                >
                  <div className="schedule-card-top">
                    <div>
                      <span className="schedule-act-label">
                        ACT {rehearsal.act}
                      </span>

                      <h3>{rehearsal.scene}</h3>
                    </div>

                    <span
                      className={
                        isPast
                          ? 'schedule-status schedule-status-past'
                          : 'schedule-status schedule-status-upcoming'
                      }
                    >
                      {isPast ? 'Past' : 'Scheduled'}
                    </span>
                  </div>

                  <div className="schedule-card-details">
                    <div className="schedule-detail">
                      <span className="schedule-detail-label">
                        Date
                      </span>
                      <strong>
                        {formatDate(rehearsal.date)}
                      </strong>
                    </div>

                    <div className="schedule-detail">
                      <span className="schedule-detail-label">
                        Time
                      </span>
                      <strong>
                        {formatTime(rehearsal.startTime)}
                        {' – '}
                        {formatTime(rehearsal.endTime)}
                        {rehearsal.room ? ` · ${rehearsal.room}` : ''}
                      </strong>
                    </div>

                    <div className="schedule-detail">
                      <span className="schedule-detail-label">
                        Required Performers
                      </span>
                      <strong>
                        {new Set(
                          rehearsal.cast.map(member => member.performer)
                        ).size}
                      </strong>
                    </div>
                  </div>

                  <div className="schedule-cast-section">
                    <h4>Required Cast</h4>

                    {rehearsal.cast.length === 0 ? (
                      <p>No performers assigned.</p>
                    ) : (
                      <div className="schedule-cast-list">
                        {rehearsal.cast.map(member => (
                          <div
                            className="schedule-cast-member"
                            key={`${member.character}-${member.performer}`}
                          >
                            <span className="schedule-cast-avatar">
                              {member.performer
                                .trim()
                                .charAt(0)
                                .toUpperCase()}
                            </span>

                            <div>
                              <strong>{member.performer}</strong>
                              <span>{member.character}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}

export default SchedulePage
