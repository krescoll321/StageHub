import { useState } from 'react'
import type { RosterEligibleMember } from '../types/roster'
import type { ConflictDetail, ConflictInput } from '../types/scheduling'
import '../styles/Conflicts.css'

type ConflictsPageProps = {
  conflicts: ConflictDetail[]
  members: RosterEligibleMember[]
  currentUserName: string
  canManageAll: boolean
  onAddConflict: (conflict: ConflictInput) => Promise<boolean>
  onUpdateConflict: (id: string, conflict: ConflictInput) => Promise<boolean>
  onDeleteConflict: (id: string) => Promise<boolean>
}

function formatDate(date: string) {
  return new Date(`${date}T12:00:00`).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  })
}

function formatTime(time: string) {
  const [hours, minutes] = time.split(':').map(Number)
  return new Date(2000, 0, 1, hours, minutes).toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit'
  })
}

function ConflictsPage({
  conflicts,
  members,
  currentUserName,
  canManageAll,
  onAddConflict,
  onUpdateConflict,
  onDeleteConflict
}: ConflictsPageProps) {
  const defaultMemberId =
    members.find(m => m.name === currentUserName)?.id ?? members[0]?.id ?? ''

  const [editingId, setEditingId] = useState<string | null>(null)
  const [memberId, setMemberId] = useState(defaultMemberId)
  const [date, setDate] = useState('')
  const [startTime, setStartTime] = useState('')
  const [endTime, setEndTime] = useState('')
  const [isHard, setIsHard] = useState(true)
  const [note, setNote] = useState('')
  const [search, setSearch] = useState('')
  const [saving, setSaving] = useState(false)

  const selectedMemberId = members.some(m => m.id === memberId)
    ? memberId
    : defaultMemberId

  const hardCount = conflicts.filter(c => c.isHard).length
  const softCount = conflicts.length - hardCount

  const validTime = Boolean(startTime && endTime && startTime < endTime)
  const completeForm = Boolean(
    date && validTime && (!canManageAll || selectedMemberId)
  )

  const filteredConflicts = conflicts.filter(c => {
    const query = search.trim().toLowerCase()
    if (!query) return true
    return (
      c.performer.toLowerCase().includes(query) ||
      c.date.includes(query) ||
      (c.note ?? '').toLowerCase().includes(query)
    )
  })

  function resetForm() {
    setEditingId(null)
    setMemberId(defaultMemberId)
    setDate('')
    setStartTime('')
    setEndTime('')
    setIsHard(true)
    setNote('')
  }

  function startEdit(conflict: ConflictDetail) {
    setEditingId(conflict.id)
    setMemberId(conflict.memberId)
    setDate(conflict.date)
    setStartTime(conflict.startTime)
    setEndTime(conflict.endTime)
    setIsHard(conflict.isHard)
    setNote(conflict.note ?? '')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function saveConflict() {
    if (!completeForm || saving) return
    const payload: ConflictInput = {
      memberId: canManageAll ? selectedMemberId || null : null,
      date,
      startTime,
      endTime,
      isHard,
      note: note.trim() || null
    }
    setSaving(true)
    try {
      const ok = editingId
        ? await onUpdateConflict(editingId, payload)
        : await onAddConflict(payload)
      if (ok) {
        resetForm()
      }
    } finally {
      setSaving(false)
    }
  }

  async function removeConflict(conflict: ConflictDetail) {
    if (saving) return
    const confirmed = window.confirm(
      `Remove conflict for ${conflict.performer} on ${formatDate(conflict.date)}?`
    )
    if (!confirmed) return
    setSaving(true)
    try {
      const ok = await onDeleteConflict(conflict.id)
      if (ok && editingId === conflict.id) {
        resetForm()
      }
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="conflicts-page">
      <div className="page-header">
        <div>
          <h1>Performer Conflicts</h1>
          <p>
            {canManageAll
              ? 'Review and manage hard unavailability and soft scheduling preferences across the company.'
              : 'Submit dates and times when you are unavailable or prefer not to be called.'}
          </p>
        </div>
      </div>

      <div className="conflicts-stats">
        <div className="conflicts-stat">
          <span>Conflicts Listed</span>
          <strong>{conflicts.length}</strong>
        </div>

        <div className="conflicts-stat">
          <span>Hard Conflicts</span>
          <strong>{hardCount}</strong>
        </div>

        <div className="conflicts-stat">
          <span>Soft Preferences</span>
          <strong>{softCount}</strong>
        </div>
      </div>

      <section className="conflicts-panel">
        <div className="conflicts-panel-heading">
          <div>
            <h2>{editingId ? 'Edit Conflict' : 'Add Conflict'}</h2>
            <p>
              Hard conflicts block scheduling; soft preferences are avoided by
              the solver when possible.
            </p>
          </div>
        </div>

        <div className="conflicts-form-grid">
          {canManageAll && (
            <div className="conflicts-field conflicts-full">
              <label htmlFor="conflict-member">Member</label>
              <select
                id="conflict-member"
                value={selectedMemberId}
                onChange={event => setMemberId(event.target.value)}
                disabled={saving}
              >
                {members.length === 0 && (
                  <option value="">No production members available</option>
                )}
                {members.map(member => (
                  <option key={member.id} value={member.id}>
                    {member.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="conflicts-field">
            <label htmlFor="conflict-date">Date</label>
            <input
              id="conflict-date"
              type="date"
              value={date}
              onChange={event => setDate(event.target.value)}
              disabled={saving}
            />
          </div>

          <div className="conflicts-field">
            <label htmlFor="conflict-type">Conflict Type</label>
            <select
              id="conflict-type"
              value={isHard ? 'hard' : 'soft'}
              onChange={event => setIsHard(event.target.value === 'hard')}
              disabled={saving}
            >
              <option value="hard">Hard Conflict (Cannot attend)</option>
              <option value="soft">Soft Preference (Prefer to avoid)</option>
            </select>
          </div>

          <div className="conflicts-field">
            <label htmlFor="conflict-start">Start Time</label>
            <input
              id="conflict-start"
              type="time"
              value={startTime}
              onChange={event => setStartTime(event.target.value)}
              disabled={saving}
            />
          </div>

          <div className="conflicts-field">
            <label htmlFor="conflict-end">End Time</label>
            <input
              id="conflict-end"
              type="time"
              value={endTime}
              onChange={event => setEndTime(event.target.value)}
              disabled={saving}
            />
          </div>

          <div className="conflicts-field conflicts-full">
            <label htmlFor="conflict-note">Reason / Note (Optional)</label>
            <input
              id="conflict-note"
              type="text"
              placeholder="Class, work shift, appointment..."
              value={note}
              onChange={event => setNote(event.target.value)}
              disabled={saving}
            />
          </div>
        </div>

        {startTime && endTime && !validTime && (
          <p className="conflicts-error">End time must be after start time.</p>
        )}

        <div className="conflicts-actions">
          <button
            type="button"
            disabled={!completeForm || saving}
            onClick={() => void saveConflict()}
          >
            {saving
              ? 'Saving...'
              : editingId
                ? 'Save Changes'
                : 'Add Conflict'}
          </button>

          {editingId && (
            <button
              type="button"
              className="conflicts-secondary-button"
              disabled={saving}
              onClick={resetForm}
            >
              Cancel
            </button>
          )}
        </div>
      </section>

      <section className="conflicts-panel">
        <div className="conflicts-panel-heading">
          <div>
            <h2>Submitted Conflicts</h2>
            <p>
              {canManageAll
                ? 'All conflicts submitted for this production.'
                : 'Your submitted availability conflicts.'}
            </p>
          </div>
        </div>

        <div className="conflicts-search">
          <input
            type="search"
            aria-label="Search conflicts"
            placeholder="Search by performer, date, or note..."
            value={search}
            onChange={event => setSearch(event.target.value)}
          />
        </div>

        {filteredConflicts.length === 0 ? (
          <div className="conflicts-empty">No conflicts recorded yet.</div>
        ) : (
          <div className="conflicts-table-wrapper">
            <table>
              <thead>
                <tr>
                  {canManageAll && <th>Performer</th>}
                  <th>Date</th>
                  <th>Time</th>
                  <th>Type</th>
                  <th>Note</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredConflicts.map(conflict => (
                  <tr key={conflict.id}>
                    {canManageAll && (
                      <td>
                        <strong>{conflict.performer}</strong>
                      </td>
                    )}
                    <td>{formatDate(conflict.date)}</td>
                    <td>
                      {formatTime(conflict.startTime)}
                      {' – '}
                      {formatTime(conflict.endTime)}
                    </td>
                    <td>
                      <span
                        className={`conflicts-badge ${conflict.isHard ? 'hard' : 'soft'}`}
                      >
                        {conflict.isHard ? 'Hard' : 'Soft'}
                      </span>
                    </td>
                    <td>{conflict.note || '—'}</td>
                    <td>
                      <div className="conflicts-row-actions">
                        <button
                          type="button"
                          disabled={saving}
                          onClick={() => startEdit(conflict)}
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          className="conflicts-remove-button"
                          disabled={saving}
                          onClick={() => void removeConflict(conflict)}
                        >
                          Remove
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}

export default ConflictsPage
