import { useState } from 'react'
import type { RehearsalScene } from '../data/rehearsalData'
import type {
  RehearsalSlot,
  RehearsalSlotInput,
  SceneInput
} from '../types/scheduling'
import '../styles/ScenesAndSlots.css'

type ScenesAndSlotsPageProps = {
  scenes: RehearsalScene[]
  slots: RehearsalSlot[]
  onAddScene: (scene: SceneInput) => Promise<boolean>
  onUpdateScene: (sceneUuid: string, scene: SceneInput) => Promise<boolean>
  onDeleteScene: (sceneUuid: string) => Promise<boolean>
  onAddSlot: (slot: RehearsalSlotInput) => Promise<boolean>
  onUpdateSlot: (slotId: string, slot: RehearsalSlotInput) => Promise<boolean>
  onDeleteSlot: (slotId: string) => Promise<boolean>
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

function durationMinutes(start: string, end: string) {
  const [sh, sm] = start.split(':').map(Number)
  const [eh, em] = end.split(':').map(Number)
  return eh * 60 + em - (sh * 60 + sm)
}

function parseOptionalInt(value: string): number | null {
  const trimmed = value.trim()
  if (!trimmed) return null
  const num = Number(trimmed)
  return Number.isInteger(num) ? num : NaN
}

function ScenesAndSlotsPage({
  scenes,
  slots,
  onAddScene,
  onUpdateScene,
  onDeleteScene,
  onAddSlot,
  onUpdateSlot,
  onDeleteSlot
}: ScenesAndSlotsPageProps) {
  const [editingSceneUuid, setEditingSceneUuid] = useState<string | null>(null)
  const [sceneLabel, setSceneLabel] = useState('')
  const [sceneTitle, setSceneTitle] = useState('')
  const [pageStart, setPageStart] = useState('')
  const [pageEnd, setPageEnd] = useState('')
  const [estMinutes, setEstMinutes] = useState('')
  const [sortOrder, setSortOrder] = useState('')
  const [savingScene, setSavingScene] = useState(false)

  const [editingSlotId, setEditingSlotId] = useState<string | null>(null)
  const [slotDate, setSlotDate] = useState('')
  const [slotStart, setSlotStart] = useState('')
  const [slotEnd, setSlotEnd] = useState('')
  const [slotRoom, setSlotRoom] = useState('')
  const [savingSlot, setSavingSlot] = useState(false)

  const parsedPageStart = parseOptionalInt(pageStart)
  const parsedPageEnd = parseOptionalInt(pageEnd)
  const parsedEstMinutes = parseOptionalInt(estMinutes)
  const parsedSortOrder = parseOptionalInt(sortOrder)

  const validPages =
    !Number.isNaN(parsedPageStart) &&
    !Number.isNaN(parsedPageEnd) &&
    (parsedPageStart === null || parsedPageStart >= 1) &&
    (parsedPageEnd === null || parsedPageEnd >= 1) &&
    (parsedPageStart === null ||
      parsedPageEnd === null ||
      parsedPageEnd >= parsedPageStart)

  const validDuration =
    !Number.isNaN(parsedEstMinutes) &&
    (parsedEstMinutes === null || parsedEstMinutes > 0)

  const validSortOrder = !Number.isNaN(parsedSortOrder)
  const completeSceneForm = Boolean(
    sceneLabel.trim() && validPages && validDuration && validSortOrder
  )

  const validSlotTime = Boolean(slotStart && slotEnd && slotStart < slotEnd)
  const completeSlotForm = Boolean(slotDate && validSlotTime)

  const uniqueRooms = new Set(
    slots.map(s => (s.room ?? '').trim()).filter(Boolean)
  )

  const sortedScenes = [...scenes].sort(
    (a, b) => (a.sortOrder ?? 0) - (b.sortOrder ?? 0)
  )

  function resetSceneForm() {
    setEditingSceneUuid(null)
    setSceneLabel('')
    setSceneTitle('')
    setPageStart('')
    setPageEnd('')
    setEstMinutes('')
    setSortOrder('')
  }

  function editScene(scene: RehearsalScene) {
    if (!scene.sceneUuid) return
    setEditingSceneUuid(scene.sceneUuid)
    setSceneLabel(scene.id)
    setSceneTitle(scene.scene)
    setPageStart(scene.pageStart != null ? String(scene.pageStart) : '')
    setPageEnd(scene.pageEnd != null ? String(scene.pageEnd) : '')
    setEstMinutes(scene.estMinutes != null ? String(scene.estMinutes) : '')
    setSortOrder(scene.sortOrder != null ? String(scene.sortOrder) : '')
  }

  async function saveScene() {
    if (!completeSceneForm || savingScene) return
    const payload: SceneInput = {
      sceneLabel: sceneLabel.trim(),
      title: sceneTitle.trim() || null,
      pageStart: parsedPageStart,
      pageEnd: parsedPageEnd,
      estMinutes: parsedEstMinutes,
      sortOrder: parsedSortOrder
    }
    setSavingScene(true)
    try {
      const ok = editingSceneUuid
        ? await onUpdateScene(editingSceneUuid, payload)
        : await onAddScene(payload)
      if (ok) {
        resetSceneForm()
      }
    } finally {
      setSavingScene(false)
    }
  }

  async function removeScene(scene: RehearsalScene) {
    if (!scene.sceneUuid || savingScene) return
    const confirmed = window.confirm(
      `Remove scene ${scene.id} (${scene.scene})?`
    )
    if (!confirmed) return
    setSavingScene(true)
    try {
      const ok = await onDeleteScene(scene.sceneUuid)
      if (ok && editingSceneUuid === scene.sceneUuid) {
        resetSceneForm()
      }
    } finally {
      setSavingScene(false)
    }
  }

  function resetSlotForm() {
    setEditingSlotId(null)
    setSlotDate('')
    setSlotStart('')
    setSlotEnd('')
    setSlotRoom('')
  }

  function editSlot(slot: RehearsalSlot) {
    setEditingSlotId(slot.id)
    setSlotDate(slot.date)
    setSlotStart(slot.startTime)
    setSlotEnd(slot.endTime)
    setSlotRoom(slot.room ?? '')
  }

  async function saveSlot() {
    if (!completeSlotForm || savingSlot) return
    const payload: RehearsalSlotInput = {
      date: slotDate,
      startTime: slotStart,
      endTime: slotEnd,
      room: slotRoom.trim() || null
    }
    setSavingSlot(true)
    try {
      const ok = editingSlotId
        ? await onUpdateSlot(editingSlotId, payload)
        : await onAddSlot(payload)
      if (ok) {
        resetSlotForm()
      }
    } finally {
      setSavingSlot(false)
    }
  }

  async function removeSlot(slot: RehearsalSlot) {
    if (savingSlot) return
    const confirmed = window.confirm(
      `Remove slot on ${formatDate(slot.date)} (${formatTime(slot.startTime)} – ${formatTime(slot.endTime)})?`
    )
    if (!confirmed) return
    setSavingSlot(true)
    try {
      const ok = await onDeleteSlot(slot.id)
      if (ok && editingSlotId === slot.id) {
        resetSlotForm()
      }
    } finally {
      setSavingSlot(false)
    }
  }

  return (
    <div className="setup-page">
      <div className="page-header">
        <div>
          <h1>Scenes &amp; Rehearsal Slots</h1>
          <p>
            Manage scenes, estimated durations, and available rehearsal windows
            used by manual and automatic scheduling.
          </p>
        </div>
      </div>

      <div className="setup-stats">
        <div className="setup-stat">
          <span>Total Scenes</span>
          <strong>{scenes.length}</strong>
        </div>

        <div className="setup-stat">
          <span>Available Slots</span>
          <strong>{slots.length}</strong>
        </div>

        <div className="setup-stat">
          <span>Configured Rooms</span>
          <strong>{uniqueRooms.size}</strong>
        </div>
      </div>

      <section className="setup-panel">
        <div className="setup-panel-heading">
          <div>
            <h2>{editingSceneUuid ? 'Edit Scene' : 'Scenes'}</h2>
            <p>
              Use labels like <code>1.1</code> or <code>2.3</code>; the leading
              number sets the Act.
            </p>
          </div>
        </div>

        <div className="setup-form-grid">
          <div className="setup-field">
            <label htmlFor="scene-label">Scene Label</label>
            <input
              id="scene-label"
              type="text"
              placeholder="e.g. 2.2"
              value={sceneLabel}
              onChange={event => setSceneLabel(event.target.value)}
              disabled={savingScene}
            />
          </div>

          <div className="setup-field">
            <label htmlFor="scene-title">Title</label>
            <input
              id="scene-title"
              type="text"
              placeholder="e.g. Scene 2"
              value={sceneTitle}
              onChange={event => setSceneTitle(event.target.value)}
              disabled={savingScene}
            />
          </div>

          <div className="setup-field">
            <label htmlFor="scene-est-minutes">Est. Minutes</label>
            <input
              id="scene-est-minutes"
              type="number"
              min={1}
              placeholder="e.g. 45"
              value={estMinutes}
              onChange={event => setEstMinutes(event.target.value)}
              disabled={savingScene}
            />
          </div>

          <div className="setup-field">
            <label htmlFor="scene-page-start">Page Start</label>
            <input
              id="scene-page-start"
              type="number"
              min={1}
              placeholder="Optional"
              value={pageStart}
              onChange={event => setPageStart(event.target.value)}
              disabled={savingScene}
            />
          </div>

          <div className="setup-field">
            <label htmlFor="scene-page-end">Page End</label>
            <input
              id="scene-page-end"
              type="number"
              min={1}
              placeholder="Optional"
              value={pageEnd}
              onChange={event => setPageEnd(event.target.value)}
              disabled={savingScene}
            />
          </div>

          <div className="setup-field">
            <label htmlFor="scene-sort-order">Sort Order</label>
            <input
              id="scene-sort-order"
              type="number"
              placeholder="Auto"
              value={sortOrder}
              onChange={event => setSortOrder(event.target.value)}
              disabled={savingScene}
            />
          </div>
        </div>

        {!validPages && (
          <p className="setup-error">
            Page numbers must be positive integers and Page End must be at least
            Page Start.
          </p>
        )}
        {!validDuration && (
          <p className="setup-error">
            Estimated duration must be a positive whole number of minutes.
          </p>
        )}

        <div className="setup-actions">
          <button
            type="button"
            disabled={!completeSceneForm || savingScene}
            onClick={() => void saveScene()}
          >
            {savingScene
              ? 'Saving...'
              : editingSceneUuid
                ? 'Save Scene'
                : 'Add Scene'}
          </button>

          {editingSceneUuid && (
            <button
              type="button"
              className="setup-secondary-button"
              disabled={savingScene}
              onClick={resetSceneForm}
            >
              Cancel
            </button>
          )}
        </div>

        {sortedScenes.length === 0 ? (
          <div className="setup-empty">No scenes configured yet.</div>
        ) : (
          <div className="setup-table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Label</th>
                  <th>Act</th>
                  <th>Title</th>
                  <th>Pages</th>
                  <th>Duration</th>
                  <th>Cast</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {sortedScenes.map(scene => (
                  <tr key={scene.sceneUuid ?? scene.id}>
                    <td>
                      <strong>{scene.id}</strong>
                    </td>
                    <td>Act {scene.act}</td>
                    <td>{scene.scene}</td>
                    <td>
                      {scene.pageStart != null && scene.pageEnd != null
                        ? `${scene.pageStart}–${scene.pageEnd}`
                        : scene.pageStart != null
                          ? `p. ${scene.pageStart}`
                          : '—'}
                    </td>
                    <td>
                      {scene.estMinutes != null ? `${scene.estMinutes} min` : '—'}
                    </td>
                    <td>{scene.cast.length}</td>
                    <td>
                      <div className="setup-row-actions">
                        <button
                          type="button"
                          disabled={savingScene || !scene.sceneUuid}
                          onClick={() => editScene(scene)}
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          className="setup-remove-button"
                          disabled={savingScene || !scene.sceneUuid}
                          onClick={() => void removeScene(scene)}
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

      <section className="setup-panel">
        <div className="setup-panel-heading">
          <div>
            <h2>{editingSlotId ? 'Edit Rehearsal Slot' : 'Rehearsal Slots'}</h2>
            <p>
              Define room and time windows available for OR-Tools automatic
              scheduling and quick manual booking.
            </p>
          </div>
        </div>

        <div className="setup-form-grid">
          <div className="setup-field">
            <label htmlFor="slot-date">Date</label>
            <input
              id="slot-date"
              type="date"
              value={slotDate}
              onChange={event => setSlotDate(event.target.value)}
              disabled={savingSlot}
            />
          </div>

          <div className="setup-field">
            <label htmlFor="slot-start">Start Time</label>
            <input
              id="slot-start"
              type="time"
              value={slotStart}
              onChange={event => setSlotStart(event.target.value)}
              disabled={savingSlot}
            />
          </div>

          <div className="setup-field">
            <label htmlFor="slot-end">End Time</label>
            <input
              id="slot-end"
              type="time"
              value={slotEnd}
              onChange={event => setSlotEnd(event.target.value)}
              disabled={savingSlot}
            />
          </div>

          <div className="setup-field">
            <label htmlFor="slot-room">Room (Optional)</label>
            <input
              id="slot-room"
              type="text"
              placeholder="e.g. Main Stage"
              value={slotRoom}
              onChange={event => setSlotRoom(event.target.value)}
              disabled={savingSlot}
            />
          </div>
        </div>

        {slotStart && slotEnd && !validSlotTime && (
          <p className="setup-error">End time must be after start time.</p>
        )}

        <div className="setup-actions">
          <button
            type="button"
            disabled={!completeSlotForm || savingSlot}
            onClick={() => void saveSlot()}
          >
            {savingSlot
              ? 'Saving...'
              : editingSlotId
                ? 'Save Slot'
                : 'Add Slot'}
          </button>

          {editingSlotId && (
            <button
              type="button"
              className="setup-secondary-button"
              disabled={savingSlot}
              onClick={resetSlotForm}
            >
              Cancel
            </button>
          )}
        </div>

        {slots.length === 0 ? (
          <div className="setup-empty">No rehearsal slots configured yet.</div>
        ) : (
          <div className="setup-table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Time</th>
                  <th>Length</th>
                  <th>Room</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {slots.map(slot => (
                  <tr key={slot.id}>
                    <td>
                      <strong>{formatDate(slot.date)}</strong>
                    </td>
                    <td>
                      {formatTime(slot.startTime)}
                      {' – '}
                      {formatTime(slot.endTime)}
                    </td>
                    <td>{durationMinutes(slot.startTime, slot.endTime)} min</td>
                    <td>{slot.room || 'Unspecified'}</td>
                    <td>
                      <div className="setup-row-actions">
                        <button
                          type="button"
                          disabled={savingSlot}
                          onClick={() => editSlot(slot)}
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          className="setup-remove-button"
                          disabled={savingSlot}
                          onClick={() => void removeSlot(slot)}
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

export default ScenesAndSlotsPage
