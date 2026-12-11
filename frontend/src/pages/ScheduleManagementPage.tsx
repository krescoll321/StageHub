
import { useState } from 'react'
import type {
  PerformerConflict,
  RehearsalScene
} from '../data/rehearsalData'
import type { ScheduledRehearsal } from '../types/rehearsal'
import type { RosterMember } from '../types/roster'
import type { RehearsalSlot } from '../types/scheduling'
import '../styles/ScheduleManagement.css'

type ScheduleManagementProps = {
  rehearsals: ScheduledRehearsal[]
  roster: RosterMember[]
  rehearsalScenes: RehearsalScene[]
  performerConflicts: PerformerConflict[]
  slots: RehearsalSlot[]
  // each resolves to false when the server refused the change
  onAddRehearsal: (rehearsal: ScheduledRehearsal) => Promise<boolean>
  onUpdateRehearsal: (rehearsal: ScheduledRehearsal) => Promise<boolean>
  onDeleteRehearsal: (id: string) => Promise<boolean>
  onGenerateSchedule: () => Promise<boolean>
  onClearSolverSchedule: () => Promise<boolean>
}

const timeSlots = [
  { start: '17:00', end: '18:00' },
  { start: '18:00', end: '19:00' },
  { start: '19:00', end: '20:00' },
  { start: '20:00', end: '21:00' },
  { start: '21:00', end: '22:00' }
]

function formatTime(time: string) {
  const [hours, minutes] = time.split(':').map(Number)

  return new Date(2000, 0, 1, hours, minutes)
    .toLocaleTimeString('en-US', {
      hour: 'numeric',
      minute: '2-digit'
    })
}

function formatDate(date: string) {
  return new Date(`${date}T12:00:00`)
    .toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    })
}

function ScheduleManagementPage({
  rehearsals,
  roster,
  rehearsalScenes,
  performerConflicts,
  slots,
  onAddRehearsal,
  onUpdateRehearsal,
  onDeleteRehearsal,
  onGenerateSchedule,
  onClearSolverSchedule
}: ScheduleManagementProps) {
  const [generating, setGenerating] = useState(false)
  const [clearingSolver, setClearingSolver] = useState(false)
  const [selectedAct, setSelectedAct] = useState(1)
  const [selectedScene, setSelectedScene] = useState('Scene 1')
  const [rehearsalDate, setRehearsalDate] = useState('')
  const [startTime, setStartTime] = useState('')
  const [endTime, setEndTime] = useState('')
  const [room, setRoom] = useState('')
  const [editingId, setEditingId] = useState<string | null>(null)

  const acts = [
    ...new Set(rehearsalScenes.map(scene => scene.act))
  ].sort((a, b) => a - b)

  const scenesForAct = rehearsalScenes.filter(
    scene => scene.act === selectedAct
  )

  const currentScene = scenesForAct.find(
    scene => scene.scene === selectedScene
  )

  // Use the editable roster instead of hardcoded cast data.
  const currentCast = currentScene
    ? roster
        .filter(member =>
          member.sceneIds.includes(currentScene.id)
        )
        .map(member => ({
          performer: member.performer,
          character: member.character
        }))
    : []

  const validTime = Boolean(
    startTime &&
    endTime &&
    startTime < endTime
  )

  const completeForm = Boolean(
    currentScene &&
    rehearsalDate &&
    validTime
  )

  function hasConflictAtTime(
    performer: string,
    date: string,
    checkStart: string,
    checkEnd: string
  ) {
    if (!date || checkStart >= checkEnd) {
      return false
    }

    // Demo performer unavailability records.
    const fixedConflict = performerConflicts.some(conflict =>
      conflict.performer === performer &&
      conflict.date === date &&
      checkStart < conflict.endTime &&
      checkEnd > conflict.startTime
    )

    // Check conflicts against existing scheduled rehearsals.
    const scheduledConflict = rehearsals.some(rehearsal =>
      rehearsal.id !== editingId &&
      rehearsal.date === date &&
      checkStart < rehearsal.endTime &&
      checkEnd > rehearsal.startTime &&
      rehearsal.cast.some(
        member => member.performer === performer
      )
    )

    return fixedConflict || scheduledConflict
  }

  const conflictingPerformers =
    completeForm
      ? currentCast.filter(member =>
          hasConflictAtTime(
            member.performer,
            rehearsalDate,
            startTime,
            endTime
          )
        )
      : []

  const slotsForDate = rehearsalDate
    ? slots.filter(slot => slot.date === rehearsalDate)
    : slots

  const suggestedSlots =
    slotsForDate.length > 0
      ? slotsForDate.map(slot => ({
          id: slot.id,
          date: slot.date,
          start: slot.startTime,
          end: slot.endTime,
          room: slot.room,
          conflicts: currentCast.filter(member =>
            hasConflictAtTime(
              member.performer,
              slot.date,
              slot.startTime,
              slot.endTime
            )
          ).length
        }))
      : rehearsalDate
        ? timeSlots.map(slot => ({
            id: `${rehearsalDate}-${slot.start}`,
            date: rehearsalDate,
            start: slot.start,
            end: slot.end,
            room: null as string | null,
            conflicts: currentCast.filter(member =>
              hasConflictAtTime(
                member.performer,
                rehearsalDate,
                slot.start,
                slot.end
              )
            ).length
          }))
        : []

  const sortedRehearsals = [...rehearsals].sort((a, b) =>
    `${a.date}T${a.startTime}`.localeCompare(
      `${b.date}T${b.startTime}`
    )
  )

  function resetForm() {
    setEditingId(null)
    setSelectedAct(1)
    setSelectedScene('Scene 1')
    setRehearsalDate('')
    setStartTime('')
    setEndTime('')
    setRoom('')
  }

  function editRehearsal(rehearsal: ScheduledRehearsal) {
    setEditingId(rehearsal.id)
    setSelectedAct(rehearsal.act)
    setSelectedScene(rehearsal.scene)
    setRehearsalDate(rehearsal.date)
    setStartTime(rehearsal.startTime)
    setEndTime(rehearsal.endTime)
    setRoom(rehearsal.room ?? '')

    window.scrollTo({
      top: 0,
      behavior: 'smooth'
    })
  }

  async function saveRehearsal() {
    if (!currentScene || !completeForm) {
      alert('Please select a valid scene, date, and time.')
      return
    }

    if (currentCast.length === 0) {
      alert('Assign at least one cast member to this scene.')
      return
    }

    if (conflictingPerformers.length > 0) {
      alert('Resolve performer conflicts before scheduling.')
      return
    }

    const rehearsal: ScheduledRehearsal = {
      id: editingId ?? crypto.randomUUID(),
      sceneId: currentScene.id,
      act: currentScene.act,
      scene: currentScene.scene,
      date: rehearsalDate,
      startTime,
      endTime,
      room: room.trim() || null,
      cast: currentCast.map(member => ({ ...member }))
    }

    if (editingId) {
      if (!(await onUpdateRehearsal(rehearsal))) return
      alert('Rehearsal updated successfully!')
    } else {
      if (!(await onAddRehearsal(rehearsal))) return
      alert('Rehearsal scheduled successfully!')
    }

    resetForm()
  }

  async function deleteRehearsal(
    rehearsal: ScheduledRehearsal
  ) {
    const confirmed = window.confirm(
      `Delete Act ${rehearsal.act} — ${rehearsal.scene} on ${formatDate(rehearsal.date)}?`
    )

    if (!confirmed) {
      return
    }

    if (!(await onDeleteRehearsal(rehearsal.id))) {
      return
    }

    if (editingId === rehearsal.id) {
      resetForm()
    }
  }

  async function generateAutomatically() {
    if (rehearsals.length > 0 || generating || clearingSolver) return
    if (!window.confirm('Generate a rehearsal schedule automatically? This saves to the database.')) return
    setGenerating(true)
    try {
      await onGenerateSchedule()
    } finally {
      setGenerating(false)
    }
  }

  async function clearSolver() {
    if (generating || clearingSolver) return
    if (!window.confirm('Clear solver-generated rehearsals without attendance or reports?')) return
    setClearingSolver(true)
    try {
      await onClearSolverSchedule()
    } finally {
      setClearingSolver(false)
    }
  }

  const hasSolverRehearsals = rehearsals.some(r => r.origin === 'solver')

  return (
    <div className="management-page">
      <div className="page-header">
        <div>
          <h1>Schedule Management</h1>
          <p>
            Plan rehearsals, review performer availability,
            and manage existing schedules.
          </p>
        </div>
      </div>

      <div className="management-panel" style={{ marginBottom: '1rem' }}>
        <h2>Automatic Scheduling</h2>
        <p>Generate rehearsals with OR-Tools using scene durations, actor availability, and room conflicts.</p>
        <div className="management-actions" style={{ marginTop: '12px' }}>
          <button
            type="button"
            onClick={generateAutomatically}
            disabled={generating || clearingSolver || rehearsals.length > 0}
          >
            {generating ? 'Generating...' : 'Generate Schedule'}
          </button>
          {hasSolverRehearsals && (
            <button
              type="button"
              className="management-secondary-button"
              onClick={clearSolver}
              disabled={generating || clearingSolver}
            >
              {clearingSolver ? 'Clearing...' : 'Clear Solver Schedule'}
            </button>
          )}
        </div>
        {rehearsals.length > 0 && (
          <p>Automatic generation is disabled because rehearsals already exist. Existing schedules are protected.</p>
        )}
      </div>

      <div className="management-stats">
        <div className="management-stat">
          <span>Total Rehearsals</span>
          <strong>{rehearsals.length}</strong>
        </div>

        <div className="management-stat">
          <span>Available Scenes</span>
          <strong>{rehearsalScenes.length}</strong>
        </div>

        <div className="management-stat">
          <span>Selected Cast</span>
          <strong>{currentCast.length}</strong>
        </div>
      </div>

      <div className="management-layout">
        <section className="management-panel">
          <div className="management-panel-heading">
            <div>
              <h2>
                {editingId
                  ? 'Edit Rehearsal'
                  : 'Create Rehearsal'}
              </h2>
              <p>
                Choose a scene and set its rehearsal time.
              </p>
            </div>

            {editingId && (
              <span className="management-editing-badge">
                Editing
              </span>
            )}
          </div>

          <div className="management-form-grid">
            <div className="management-field">
              <label htmlFor="management-act">
                Act
              </label>

              <select
                id="management-act"
                value={selectedAct}
                onChange={event => {
                  const act = Number(event.target.value)

                  setSelectedAct(act)

                  const firstScene = rehearsalScenes.find(
                    scene => scene.act === act
                  )

                  setSelectedScene(firstScene?.scene ?? '')
                }}
              >
                {acts.map(act => (
                  <option key={act} value={act}>
                    Act {act}
                  </option>
                ))}
              </select>
            </div>

            <div className="management-field">
              <label htmlFor="management-scene">
                Scene
              </label>

              <select
                id="management-scene"
                value={selectedScene}
                onChange={event =>
                  setSelectedScene(event.target.value)
                }
              >
                {scenesForAct.map(scene => (
                  <option
                    key={scene.id}
                    value={scene.scene}
                  >
                    {scene.scene}
                  </option>
                ))}
              </select>
            </div>

            <div className="management-field management-full">
              <label htmlFor="management-date">
                Rehearsal Date
              </label>

              <input
                id="management-date"
                type="date"
                value={rehearsalDate}
                onChange={event =>
                  setRehearsalDate(event.target.value)
                }
              />
            </div>

            <div className="management-field">
              <label htmlFor="management-start">
                Start Time
              </label>

              <input
                id="management-start"
                type="time"
                value={startTime}
                onChange={event =>
                  setStartTime(event.target.value)
                }
              />
            </div>

            <div className="management-field">
              <label htmlFor="management-end">
                End Time
              </label>

              <input
                id="management-end"
                type="time"
                value={endTime}
                onChange={event =>
                  setEndTime(event.target.value)
                }
              />
            </div>

            <div className="management-field management-full">
              <label htmlFor="management-room">
                Room (Optional)
              </label>

              <input
                id="management-room"
                type="text"
                placeholder="e.g. Main Stage"
                value={room}
                onChange={event =>
                  setRoom(event.target.value)
                }
              />
            </div>
          </div>

          {startTime && endTime && !validTime && (
            <p className="management-error">
              End time must be after start time.
            </p>
          )}

          <div className="management-actions">
            <button
              type="button"
              onClick={saveRehearsal}
              disabled={
                !completeForm ||
                currentCast.length === 0 ||
                conflictingPerformers.length > 0
              }
            >
              {editingId
                ? 'Save Changes'
                : 'Schedule Rehearsal'}
            </button>

            {editingId && (
              <button
                type="button"
                className="management-secondary-button"
                onClick={resetForm}
              >
                Cancel Editing
              </button>
            )}
          </div>
        </section>

        <section className="management-panel">
          <div className="management-panel-heading">
            <div>
              <h2>Performer Availability</h2>
              <p>
                Check cast availability for the selected time.
              </p>
            </div>
          </div>

          {!completeForm ? (
            <div className="management-notice">
              Select a scene, date, and valid time
              to check availability.
            </div>
          ) : (
            <div
              className={
                conflictingPerformers.length > 0
                  ? 'management-notice management-notice-error'
                  : 'management-notice management-notice-success'
              }
            >
              {conflictingPerformers.length > 0
                ? `${conflictingPerformers.length} performer conflict(s) found`
                : 'All required performers are available'}
            </div>
          )}

          <div className="management-cast-list">
            {currentCast.length === 0 ? (
              <div className="management-notice">
                No performers are assigned to this scene.
                Add cast members through the Roster page.
              </div>
            ) : (
              currentCast.map(member => {
                const conflict =
                  completeForm &&
                  hasConflictAtTime(
                    member.performer,
                    rehearsalDate,
                    startTime,
                    endTime
                  )

                return (
                  <div
                    className="management-cast-row"
                    key={`${member.character}-${member.performer}`}
                  >
                    <div className="management-cast-person">
                      <span className="management-avatar">
                        {member.performer.charAt(0).toUpperCase()}
                      </span>

                      <div>
                        <strong>{member.performer}</strong>
                        <span>{member.character}</span>
                      </div>
                    </div>

                    <span
                      className={
                        !completeForm
                          ? 'management-availability pending'
                          : conflict
                            ? 'management-availability conflict'
                            : 'management-availability available'
                      }
                    >
                      {!completeForm
                        ? 'Pending'
                        : conflict
                          ? 'Conflict'
                          : 'Available'}
                    </span>
                  </div>
                )
              })
            )}
          </div>
        </section>
      </div>

      <section className="management-panel management-slots-panel">
        <div className="management-panel-heading">
          <div>
            <h2>Suggested Rehearsal Times</h2>
            <p>
              {slots.length > 0
                ? 'Choose a configured rehearsal slot or enter any custom time above.'
                : 'Quickly select an available one-hour time slot.'}
            </p>
          </div>
        </div>

        {suggestedSlots.length === 0 ? (
          <div className="management-notice">
            Select a rehearsal date to see suggested times.
          </div>
        ) : (
          <div className="management-slots-grid">
            {suggestedSlots.map(slot => (
              <button
                type="button"
                key={slot.id}
                className={
                  `management-slot ${
                    rehearsalDate === slot.date &&
                    startTime === slot.start &&
                    endTime === slot.end &&
                    (slot.room ?? '') === room
                      ? 'management-slot-selected'
                      : ''
                  }`
                }
                onClick={() => {
                  setRehearsalDate(slot.date)
                  setStartTime(slot.start)
                  setEndTime(slot.end)
                  if (slot.room !== null) {
                    setRoom(slot.room)
                  }
                }}
              >
                <strong>
                  {!rehearsalDate ? `${formatDate(slot.date)} · ` : ''}
                  {formatTime(slot.start)}
                  {' – '}
                  {formatTime(slot.end)}
                  {slot.room ? ` · ${slot.room}` : ''}
                </strong>

                <span
                  className={
                    slot.conflicts > 0
                      ? 'management-slot-conflict'
                      : 'management-slot-available'
                  }
                >
                  {slot.conflicts > 0
                    ? `${slot.conflicts} conflict(s)`
                    : 'Available'}
                </span>
              </button>
            ))}
          </div>
        )}
      </section>

      <section className="management-panel management-saved-panel">
        <div className="management-panel-heading">
          <div>
            <h2>Scheduled Rehearsals</h2>
            <p>
              Edit or remove previously scheduled rehearsals.
            </p>
          </div>

          <span className="management-count">
            {sortedRehearsals.length} rehearsals
          </span>
        </div>

        {sortedRehearsals.length === 0 ? (
          <div className="management-notice">
            No rehearsals have been scheduled yet.
          </div>
        ) : (
          <div className="management-rehearsal-list">
            {sortedRehearsals.map(rehearsal => (
              <div
                className="management-rehearsal-row"
                key={rehearsal.id}
              >
                <div className="management-rehearsal-info">
                  <span className="management-rehearsal-act">
                    ACT {rehearsal.act}
                  </span>

                  <h3>{rehearsal.scene}</h3>

                  <p>
                    {formatDate(rehearsal.date)}
                    {' · '}
                    {formatTime(rehearsal.startTime)}
                    {' – '}
                    {formatTime(rehearsal.endTime)}
                    {rehearsal.room ? ` · ${rehearsal.room}` : ''}
                  </p>

                  <span className="management-rehearsal-cast">
                    {rehearsal.cast.length} cast assignment(s)
                  </span>
                </div>

                <div className="management-rehearsal-actions">
                  <button
                    type="button"
                    className="management-edit-button"
                    onClick={() =>
                      editRehearsal(rehearsal)
                    }
                  >
                    Edit
                  </button>

                  <button
                    type="button"
                    className="management-delete-button"
                    onClick={() =>
                      deleteRehearsal(rehearsal)
                    }
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

export default ScheduleManagementPage
