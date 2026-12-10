import { useEffect, useState } from 'react'
import { api, downloadPdf } from '../api'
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

type AttendanceRecord = {
  memberId: string
  performer: string
  character: string
  status: string
}

type Props = {
  rehearsals: ScheduledRehearsal[]
  canCreate: boolean
  canViewAttendance: boolean
}

const emptyFields: ReportFields = {
  staffPresent: '',
  calledToday: '',
  late: '',
  absent: '',
  injuries: '',
  illnesses: '',
  timekeeping: '',
  productionNotes: '',
  rehearsalNotes: ''
}

const fieldNames: {
  key: keyof ReportFields
  label: string
}[] = [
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
  const parsed = new Date(`${date}T12:00:00`)

  if (Number.isNaN(parsed.getTime())) {
    return date || 'Not specified'
  }

  return parsed.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  })
}

function performerNames(rows: AttendanceRecord[]) {
  const unique = new Map(
    rows.map(row => [row.memberId, row.performer])
  )

  return [...unique.values()].join(', ')
}

function ReportsPage({ rehearsals, canCreate, canViewAttendance }: Props) {
  const [preferredId, setPreferredId] = useState('')
  const [fields, setFields] = useState<ReportFields>(emptyFields)
  const [reports, setReports] = useState<SavedReport[]>([])
  const [selectedReportId, setSelectedReportId] = useState('')
  const [busy, setBusy] = useState(false)
  const [downloading, setDownloading] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const rehearsalId = rehearsals.some(
    item => item.id === preferredId
  )
    ? preferredId
    : (rehearsals[0]?.id ?? '')

  const chosenRehearsal = rehearsals.find(
    r => r.id === rehearsalId
  )

  const selectedReport = reports.find(
    r => r.id === selectedReportId
  )

  useEffect(() => {
    let active = true

    api<SavedReport[]>('/reports')
      .then(data => {
        if (active) setReports(data)
      })
      .catch(err => {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load reports.'
          )
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [])

  function updateField(
    key: keyof ReportFields,
    value: string
  ) {
    setFields(previous => ({
      ...previous,
      [key]: value
    }))
  }

  async function loadAttendance() {
    if (!rehearsalId || !canCreate || !canViewAttendance || busy) return

    setBusy(true)
    setError('')
    setMessage('')

    try {
      const rows = await api<AttendanceRecord[]>(
        `/rehearsals/${rehearsalId}/attendance`
      )

      setFields(previous => ({
        ...previous,
        calledToday: performerNames(rows),
        late: performerNames(
          rows.filter(r => r.status === 'late')
        ),
        absent: performerNames(
          rows.filter(r => r.status === 'absent')
        )
      }))

      setMessage(
        'Attendance loaded into the form. Review before saving.'
      )
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to load attendance.'
      )
    } finally {
      setBusy(false)
    }
  }

  async function saveReport() {
    if (!rehearsalId || !canCreate || busy || loading) return

    setBusy(true)
    setError('')
    setMessage('')

    try {
      const saved = await api<SavedReport>(
        `/rehearsals/${rehearsalId}/reports`,
        'POST',
        fields
      )

      setReports(previous => [saved, ...previous])
      setSelectedReportId(saved.id)
      setMessage('Report saved successfully.')
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to save report.'
      )
    } finally {
      setBusy(false)
    }
  }

  async function handleDownload() {
    if (!selectedReport || downloading) return

    setDownloading(true)
    setError('')
    setMessage('')

    try {
      await downloadPdf(
        `/reports/${selectedReport.id}/pdf`,
        `StageHub-Rehearsal-Report-${selectedReport.date}-${selectedReport.id.slice(0, 8)}.pdf`
      )

      setMessage('PDF download started.')
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to download report.'
      )
    } finally {
      setDownloading(false)
    }
  }

  return (
    <div className="reports-page">
      <div className="page-header">
        <div>
          <h1>Rehearsal Reports</h1>
          <p>
            Create, review, and download rehearsal reports
            for the production.
          </p>
        </div>
      </div>

      {error && (
        <p className="report-error" role="alert">
          {error}
        </p>
      )}

      {message && (
        <p className="report-success" role="status">
          {message}
        </p>
      )}

      {canCreate ? (
        <div className="report-form">
          <h2>Create Rehearsal Report</h2>

          <label htmlFor="report-rehearsal">
            Rehearsal
          </label>

          <select
            id="report-rehearsal"
            value={rehearsalId}
            disabled={busy}
            onChange={e => {
              setPreferredId(e.target.value)
              setFields({ ...emptyFields })
              setSelectedReportId('')
              setError('')
              setMessage('')
            }}
          >
            {rehearsals.length === 0 && (
              <option value="">
                No rehearsals scheduled
              </option>
            )}

            {rehearsals.map(r => (
              <option key={r.id} value={r.id}>
                {r.date} · {r.startTime}–{r.endTime} · {r.scene}
              </option>
            ))}
          </select>

          <p>
            <strong>Date:</strong>{' '}
            {chosenRehearsal
              ? readableDate(chosenRehearsal.date)
              : 'Select a rehearsal'}
          </p>

          {canViewAttendance && (
            <button
              type="button"
              className="report-attendance-button"
              disabled={!rehearsalId || busy}
              onClick={() => void loadAttendance()}
            >
              Fill From Recorded Attendance
            </button>
          )}

          <fieldset
            className="report-fields"
            disabled={busy || !rehearsalId}
          >
            {fieldNames.map(({ key, label }) => (
              <div key={key} className="report-field">
                <label htmlFor={`report-${key}`}>
                  {label}
                </label>

                {[
                  'timekeeping',
                  'productionNotes',
                  'rehearsalNotes'
                ].includes(key) ? (
                  <textarea
                    id={`report-${key}`}
                    value={fields[key]}
                    onChange={e =>
                      updateField(key, e.target.value)
                    }
                  />
                ) : (
                  <input
                    id={`report-${key}`}
                    type="text"
                    value={fields[key]}
                    onChange={e =>
                      updateField(key, e.target.value)
                    }
                  />
                )}
              </div>
            ))}
          </fieldset>

          <button
            type="button"
            disabled={!rehearsalId || busy || loading}
            onClick={() => void saveReport()}
          >
            {busy
              ? 'Working…'
              : 'Generate and Save Report'}
          </button>
        </div>
      ) : (
        <p className="report-readonly">
          You have permission to view and download saved
          reports, but not create them.
        </p>
      )}

      <div className="report-preview">
        <div className="report-history-heading">
          <h2>Saved Rehearsal Reports</h2>

          <span className="report-count">
            {reports.length} saved
          </span>
        </div>

        {loading && <p>Loading reports…</p>}

        {!loading && reports.length === 0 && (
          <p>No reports saved yet.</p>
        )}

        <select
          aria-label="Select saved report"
          value={selectedReportId}
          disabled={loading || downloading}
          onChange={e => {
            setSelectedReportId(e.target.value)
            setMessage('')
            setError('')
          }}
        >
          <option value="">
            Select a saved report
          </option>

          {reports.map(r => (
            <option key={r.id} value={r.id}>
              {r.date} — {r.author} — {r.id.slice(0, 8)}
            </option>
          ))}
        </select>

        {selectedReport && (
          <>
            <div className="report-preview-header">
              <div>
                <p className="report-label">STAGE HUB</p>
                <h2>Rehearsal Report</h2>
              </div>

              <strong>
                {readableDate(selectedReport.date)}
              </strong>
            </div>

            <p>
              <strong>Author:</strong>{' '}
              {selectedReport.author}
            </p>

            {fieldNames.map(({ key, label }) => (
              <div key={key} className="report-section">
                <h3>{label}</h3>
                <p>
                  {selectedReport[key] || 'None provided'}
                </p>
              </div>
            ))}

            <div className="report-actions">
              <button
                type="button"
                className="report-download-button"
                disabled={downloading}
                onClick={() => void handleDownload()}
              >
                {downloading
                  ? 'Preparing PDF…'
                  : 'Download PDF'}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  )
}

export default ReportsPage
