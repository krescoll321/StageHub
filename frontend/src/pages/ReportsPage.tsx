import { useEffect, useState } from 'react'
import { api } from '../api'
import type { ScheduledRehearsal } from '../types/rehearsal'
import '../styles/Report.css'

type ReportFields = {
  staffPresent: string
  calledToday: string
  late: string
  absent: string
  injuries: string
  illnesses: string
  timekeeping: string
  productionNotes: string
  rehearsalNotes: string
}
type SavedReport = ReportFields & {
  id: string
  rehearsalId: string
  date: string
  author: string
  createdAt: string
}
type AttendanceRecord = { memberId: string; performer: string; character: string; status: string }
type Props = { rehearsals: ScheduledRehearsal[]; canCreate: boolean }
const emptyFields: ReportFields = {
  staffPresent: '', calledToday: '', late: '', absent: '', injuries: '',
  illnesses: '', timekeeping: '', productionNotes: '', rehearsalNotes: ''
}
const fieldNames: { key: keyof ReportFields; label: string }[] = [
  { key: 'staffPresent', label: 'Staff Present' },
  { key: 'calledToday', label: 'Called Today' },
  { key: 'late', label: 'Late' },
  { key: 'absent', label: 'Absent' },
  { key: 'injuries', label: 'Injuries' },
  { key: 'illnesses', label: 'Illnesses' },
  { key: 'timekeeping', label: 'Timekeeping' },
  { key: 'productionNotes', label: 'Production Notes' },
  { key: 'rehearsalNotes', label: 'Rehearsal Notes' }
]
function readableDate(date: string) {
  return new Date(`${date}T12:00:00`).toLocaleDateString('en-US', {
    year: 'numeric', month: 'long', day: 'numeric'
  })
}

function ReportsPage({ rehearsals, canCreate }: Props) {
  const [rehearsalId, setRehearsalId] = useState(rehearsals[0]?.id ?? '')
  const [fields, setFields] = useState<ReportFields>(emptyFields)
  const [reports, setReports] = useState<SavedReport[]>([])
  const [selectedReportId, setSelectedReportId] = useState('')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const chosenRehearsal = rehearsals.find(r => r.id === rehearsalId)
  const selectedReport = reports.find(r => r.id === selectedReportId)

  useEffect(() => {
    if (!rehearsals.some(r => r.id === rehearsalId)) setRehearsalId(rehearsals[0]?.id ?? '')
  }, [rehearsals, rehearsalId])

  useEffect(() => {
    let active = true
    setLoading(true)
    api<SavedReport[]>('/reports')
      .then(data => { if (active) setReports(data) })
      .catch(err => { if (active) setError(err instanceof Error ? err.message : 'Unable to load reports') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  function updateField(key: keyof ReportFields, value: string) {
    setFields(previous => ({ ...previous, [key]: value }))
  }

  async function loadAttendance() {
    if (!rehearsalId) return
    setBusy(true); setError(''); setMessage('')
    try {
      const rows = await api<AttendanceRecord[]>(`/rehearsals/${rehearsalId}/attendance`)
      setFields(previous => ({
        ...previous,
        calledToday: rows.map(r => r.performer).join(', '),
        late: rows.filter(r => r.status === 'late').map(r => r.performer).join(', '),
        absent: rows.filter(r => r.status === 'absent').map(r => r.performer).join(', ')
      }))
      setMessage('Attendance loaded into the form. Review before saving.')
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to load attendance') }
    finally { setBusy(false) }
  }

  async function saveReport() {
    if (!rehearsalId || !canCreate || busy) return
    setBusy(true); setError(''); setMessage('')
    try {
      const saved = await api<SavedReport>(`/rehearsals/${rehearsalId}/reports`, 'POST', fields)
      setReports(previous => [saved, ...previous])
      setSelectedReportId(saved.id)
      setMessage('Report saved to the database.')
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to save report') }
    finally { setBusy(false) }
  }

  return (
    <div>
      <h1>Rehearsal Reports</h1>
      <p>Create and review saved reports for the production.</p>
      {error && <p role="alert" style={{ color: '#b42318' }}>{error}</p>}
      {message && <p role="status">{message}</p>}
      <div className="report-form">
        <label htmlFor="report-rehearsal">Rehearsal</label>
        <select id="report-rehearsal" value={rehearsalId}
          onChange={e => { setRehearsalId(e.target.value); setFields({ ...emptyFields }); setSelectedReportId('') }}>
          {rehearsals.length === 0 && <option value="">No rehearsals scheduled</option>}
          {rehearsals.map(r => <option key={r.id} value={r.id}>
            {r.date} · {r.startTime}–{r.endTime} · {r.scene}
          </option>)}
        </select>
        <p><strong>Date:</strong> {chosenRehearsal ? readableDate(chosenRehearsal.date) : 'Select a rehearsal'}</p>
        <button type="button" disabled={!rehearsalId || busy} onClick={() => void loadAttendance()}>
          Fill From Recorded Attendance
        </button>
        {fieldNames.map(({ key, label }) => (
          <div key={key} style={{ marginTop: 16 }}>
            <label htmlFor={`report-${key}`}>{label}</label>
            {['timekeeping', 'productionNotes', 'rehearsalNotes'].includes(key) ? (
              <textarea id={`report-${key}`} value={fields[key]} onChange={e => updateField(key, e.target.value)} />
            ) : (
              <input id={`report-${key}`} type="text" value={fields[key]}
                onChange={e => updateField(key, e.target.value)} />
            )}
          </div>
        ))}
        <button type="button" disabled={!rehearsalId || !canCreate || busy} onClick={() => void saveReport()}>
          {busy ? 'Working…' : 'Generate and Save Report'}
        </button>
        {!canCreate && <p>You have permission to view reports, but not create them.</p>}
      </div>
      <div className="report-preview">
        <h2>Saved Rehearsal Reports</h2>
        {loading && <p>Loading reports…</p>}
        {!loading && reports.length === 0 && <p>No reports saved yet.</p>}
        <select aria-label="Select saved report" value={selectedReportId}
          onChange={e => setSelectedReportId(e.target.value)}>
          <option value="">Select a saved report</option>
          {reports.map(r => <option key={r.id} value={r.id}>
            {r.date} — {r.author} — {r.id.slice(0, 8)}
          </option>)}
        </select>
        {selectedReport && (
          <>
            <div className="report-preview-header"><div><p className="report-label">STAGE HUB</p><h2>Rehearsal Report</h2></div>
              <strong>{readableDate(selectedReport.date)}</strong></div>
            <p><strong>Author:</strong> {selectedReport.author}</p>
            {fieldNames.map(({ key, label }) => (
              <div key={key} className="report-section"><h3>{label}</h3>
                <p>{selectedReport[key] || 'None provided'}</p></div>
            ))}
          </>
        )}
      </div>
    </div>
  )
}
export default ReportsPage
