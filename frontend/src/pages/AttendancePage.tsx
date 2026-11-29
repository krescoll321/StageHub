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

function AttendancePage({ rehearsals, canEdit }: AttendancePageProps) {
  const [preferredId, setPreferredId] = useState('')
  const selectedId = rehearsals.some(item => item.id === preferredId)
    ? preferredId : (rehearsals[0]?.id ?? '')

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Attendance</h1>
          <p>Track performer attendance for a specific rehearsal. Changes save automatically.</p>
        </div>
      </div>
      <div style={{ marginBottom: 24 }}>
        <label htmlFor="rehearsal-attendance-select" style={{ display: 'block', marginBottom: 8 }}>
          <strong>Choose rehearsal</strong>
        </label>
        <select
          id="rehearsal-attendance-select"
          value={selectedId}
          onChange={event => setPreferredId(event.target.value)}
          style={{ maxWidth: '100%', padding: 12 }}
        >
          {rehearsals.length === 0 && <option value="">No rehearsals scheduled</option>}
          {rehearsals.map(rehearsal => (
            <option key={rehearsal.id} value={rehearsal.id}>
              {rehearsal.date} · {rehearsal.startTime}–{rehearsal.endTime} · {rehearsal.scene}
            </option>
          ))}
        </select>
      </div>
      <AttendanceForRehearsal key={selectedId} selectedId={selectedId} canEdit={canEdit} />
    </div>
  )
}

function AttendanceForRehearsal({ selectedId, canEdit }: { selectedId: string; canEdit: boolean }) {
  const [rows, setRows] = useState<AttendanceRow[]>([])
  const [loading, setLoading] = useState(Boolean(selectedId))
  const [savingId, setSavingId] = useState<string | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!selectedId) return
    let cancelled = false
    api<AttendanceRow[]>(`/rehearsals/${selectedId}/attendance`)
      .then(result => {
        if (!cancelled) setRows(result)
      })
      .catch(err => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Unable to load attendance.')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => { cancelled = true }
  }, [selectedId])

  async function changeStatus(memberId: string, status: AttendanceStatus) {
    if (!selectedId || !canEdit || savingId) return
    setSavingId(memberId)
    setError('')
    try {
      await api(
        `/rehearsals/${selectedId}/attendance/${memberId}`,
        'PUT',
        { status }
      )
      setRows(previous =>
        previous.map(row => row.memberId === memberId ? { ...row, status } : row)
      )
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save attendance.')
    } finally {
      setSavingId(null)
    }
  }

  const counts = {
    present: rows.filter(row => row.status === 'present').length,
    late: rows.filter(row => row.status === 'late').length,
    absent: rows.filter(row => row.status === 'absent').length
  }

  return (
    <div>
      <div className="attendance-summary">
        <div className="summary-item"><span className="status-badge present">Present</span><strong>{counts.present}</strong></div>
        <div className="summary-item"><span className="status-badge late">Late</span><strong>{counts.late}</strong></div>
        <div className="summary-item"><span className="status-badge absent">Absent</span><strong>{counts.absent}</strong></div>
      </div>
      {error && <p role="alert" style={{ color: '#b42318', marginBottom: 16 }}>{error}</p>}
      {loading && <p>Loading attendance…</p>}
      {!loading && selectedId && rows.length === 0 && !error && <p>No performers are assigned to this rehearsal.</p>}
      {rows.length > 0 && (
        <table>
          <thead><tr><th>Performer</th><th>Character</th><th>Status</th></tr></thead>
          <tbody>
            {rows.map(row => (
              <tr key={row.memberId}>
                <td><strong>{row.performer}</strong></td>
                <td>{row.character}</td>
                <td>
                  <select
                    aria-label={`Attendance for ${row.performer}`}
                    value={row.status}
                    disabled={!canEdit || savingId !== null}
                    onChange={event => void changeStatus(row.memberId, event.target.value as AttendanceStatus)}
                  >
                    {(Object.keys(labels) as AttendanceStatus[]).map(status => (
                      <option key={status} value={status}>{labels[status]}</option>
                    ))}
                  </select>
                  {' '}
                  <span className={`status-badge ${row.status.replace('_', '-')}`}>{labels[row.status]}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
export default AttendancePage
