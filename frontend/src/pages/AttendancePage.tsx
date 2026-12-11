
import { useEffect, useState } from 'react'
import { api } from '../api'
import type { ScheduledRehearsal } from '../types/rehearsal'
import '../styles/Attendance.css'

type AttendanceStatus = 'not_marked' | 'present' | 'late' | 'absent'

type AttendanceRow = {
  memberId: string
  performer: string
  character: string
  status: AttendanceStatus
}

type AttendancePageProps = {
  rehearsals: ScheduledRehearsal[]
  canEdit: boolean
}

const labels: Record<AttendanceStatus, string> = {
  not_marked: 'Not Marked',
  present: 'Present',
  late: 'Late',
  absent: 'Absent'
}

function AttendancePage({
  rehearsals,
  canEdit
}: AttendancePageProps) {
  const [preferredId, setPreferredId] = useState('')
  const [saving, setSaving] = useState(false)

  const selectedId = rehearsals.some(
    item => item.id === preferredId
  )
    ? preferredId
    : (rehearsals[0]?.id ?? '')

  return (
    <div className="attendance-page">
      <div className="page-header">
        <div>
          <h1>Attendance</h1>
          <p>
            Track performer attendance for each rehearsal.
            Changes save automatically.
          </p>
        </div>
      </div>

      <div className="attendance-selector">
        <label htmlFor="rehearsal-attendance-select">
          Choose Rehearsal
        </label>

        <select
          id="rehearsal-attendance-select"
          value={selectedId}
          disabled={saving}
          onChange={event =>
            setPreferredId(event.target.value)
          }
        >
          {rehearsals.length === 0 && (
            <option value="">
              No rehearsals scheduled
            </option>
          )}

          {rehearsals.map(rehearsal => (
            <option
              key={rehearsal.id}
              value={rehearsal.id}
            >
              {rehearsal.date} · {rehearsal.startTime}–
              {rehearsal.endTime} · {rehearsal.scene}
            </option>
          ))}
        </select>
      </div>

      {!canEdit && (
        <p className="attendance-readonly">
          You have permission to view attendance,
          but not modify it.
        </p>
      )}

      <AttendanceForRehearsal
        key={selectedId}
        selectedId={selectedId}
        canEdit={canEdit}
        onSavingChange={setSaving}
      />
    </div>
  )
}

function AttendanceForRehearsal({
  selectedId,
  canEdit,
  onSavingChange
}: {
  selectedId: string
  canEdit: boolean
  onSavingChange: (saving: boolean) => void
}) {
  const [rows, setRows] = useState<AttendanceRow[]>([])
  const [loading, setLoading] = useState(Boolean(selectedId))
  const [savingId, setSavingId] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [loadFailed, setLoadFailed] = useState(false)

  useEffect(() => {
    if (!selectedId) return

    let cancelled = false

    api<AttendanceRow[]>(
      `/rehearsals/${selectedId}/attendance`
    )
      .then(result => {
        if (!cancelled) {
          setRows(result)
        }
      })
      .catch(err => {
        if (!cancelled) {
          setLoadFailed(true)
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load attendance.'
          )
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [selectedId])

  async function changeStatus(
    memberId: string,
    status: AttendanceStatus
  ) {
    if (!selectedId || !canEdit || savingId) return

    setSavingId(memberId)
    onSavingChange(true)
    setError('')
    setMessage('')

    try {
      await api(
        `/rehearsals/${selectedId}/attendance/${memberId}`,
        'PUT',
        { status }
      )

      setRows(previous =>
        previous.map(row =>
          row.memberId === memberId
            ? { ...row, status }
            : row
        )
      )

      setMessage('Attendance saved.')
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to save attendance.'
      )
    } finally {
      setSavingId(null)
      onSavingChange(false)
    }
  }

  const counts = {
    total: rows.length,
    present: rows.filter(
      row => row.status === 'present'
    ).length,
    late: rows.filter(
      row => row.status === 'late'
    ).length,
    absent: rows.filter(
      row => row.status === 'absent'
    ).length,
    notMarked: rows.filter(
      row => row.status === 'not_marked'
    ).length
  }

  const recorded =
    counts.present + counts.late + counts.absent

  const completion = counts.total > 0
    ? Math.round((recorded / counts.total) * 100)
    : 0

  const summaryItems = [
    {
      label: 'Total Called',
      value: counts.total,
      className: 'total'
    },
    {
      label: 'Present',
      value: counts.present,
      className: 'present'
    },
    {
      label: 'Late',
      value: counts.late,
      className: 'late'
    },
    {
      label: 'Absent',
      value: counts.absent,
      className: 'absent'
    },
    {
      label: 'Not Marked',
      value: counts.notMarked,
      className: 'not-marked'
    }
  ]

  if (!selectedId) {
    return (
      <div className="attendance-empty">
        No rehearsals are currently scheduled.
      </div>
    )
  }

  if (loading) {
    return (
      <div className="attendance-empty" role="status">
        Loading attendance…
      </div>
    )
  }

  if (loadFailed) {
    return (
      <p className="attendance-error" role="alert">
        {error}
      </p>
    )
  }

  return (
    <div>
      <div className="attendance-summary">
        {summaryItems.map(item => (
          <div
            key={item.className}
            className={`attendance-summary-card ${item.className}`}
          >
            <span>{item.label}</span>
            <strong>{item.value}</strong>
          </div>
        ))}
      </div>

      {counts.total > 0 && (
        <div className="attendance-progress">
          <div className="attendance-progress-heading">
            <strong>Attendance Recorded</strong>
            <strong>{completion}%</strong>
          </div>

          <progress
            className="attendance-progress-bar"
            value={recorded}
            max={counts.total}
            aria-label="Attendance recording completion"
          />

          <p>
            {recorded} of {counts.total} performers marked
          </p>
        </div>
      )}

      {error && (
        <p className="attendance-error" role="alert">
          {error}
        </p>
      )}

      {rows.length === 0 ? (
        <div className="attendance-empty">
          No performers are assigned to this rehearsal.
        </div>
      ) : (
        <div className="attendance-table-card">
          <div className="attendance-table-heading">
            <div>
              <h2>Called Performers</h2>
              <p>{counts.total} assigned to this rehearsal</p>
            </div>

            {canEdit && (
              <span
                className="attendance-save-status"
                role="status"
              >
                {savingId
                  ? 'Saving…'
                  : message || 'Changes save automatically'}
              </span>
            )}
          </div>

          <div className="attendance-table-wrapper">
            <table className="attendance-table">
              <thead>
                <tr>
                  <th>Performer</th>
                  <th>Character</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {rows.map(row => (
                  <tr key={row.memberId}>
                    <td>
                      <strong>{row.performer}</strong>
                    </td>

                    <td>{row.character}</td>

                    <td>
                      {canEdit ? (
                        <select
                          className={`attendance-status-select ${row.status.replace('_', '-')}`}
                          aria-label={`Attendance for ${row.performer}`}
                          value={row.status}
                          disabled={savingId !== null}
                          onChange={event =>
                            void changeStatus(
                              row.memberId,
                              event.target.value as AttendanceStatus
                            )
                          }
                        >
                          {(
                            Object.keys(labels) as AttendanceStatus[]
                          ).map(status => (
                            <option
                              key={status}
                              value={status}
                            >
                              {labels[status]}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <span
                          className={`attendance-status-label ${row.status.replace('_', '-')}`}
                        >
                          {labels[row.status]}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

export default AttendancePage
