import { useEffect, useState } from 'react'
import { api } from '../api'
import type { ScheduledRehearsal } from '../types/rehearsal'

type Preview = {
  memberId: string
  performer: string
  phoneStatus: 'ready' | 'missing_phone'
  message: string
  sent: boolean
}

type Props = { rehearsals: ScheduledRehearsal[] }

function RemindersPage({ rehearsals }: Props) {
  const [rehearsalId, setRehearsalId] = useState(rehearsals[0]?.id ?? '')
  const [previews, setPreviews] = useState<Preview[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!rehearsals.some(rehearsal => rehearsal.id === rehearsalId)) {
      setRehearsalId(rehearsals[0]?.id ?? '')
    }
  }, [rehearsals, rehearsalId])

  useEffect(() => {
    setPreviews([])
    setError('')
  }, [rehearsalId])

  async function preview() {
    if (!rehearsalId || loading) return
    setLoading(true)
    setError('')
    setPreviews([])
    try {
      const result = await api<Preview[]>(`/rehearsals/${rehearsalId}/reminders/preview`)
      setPreviews(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to preview reminders.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Rehearsal Reminders</h1>
          <p>Preview messages for called performers. Preview only: no SMS is sent.</p>
        </div>
      </div>
      <div style={{ marginBottom: 24 }}>
        <label htmlFor="reminder-rehearsal"><strong>Rehearsal</strong></label>
        <br />
        <select
          id="reminder-rehearsal"
          value={rehearsalId}
          onChange={event => setRehearsalId(event.target.value)}
          style={{ padding: 12, maxWidth: '100%', marginTop: 8 }}
        >
          {rehearsals.length === 0 && <option value="">No rehearsals scheduled</option>}
          {rehearsals.map(rehearsal => (
            <option key={rehearsal.id} value={rehearsal.id}>
              {rehearsal.date} · {rehearsal.startTime}–{rehearsal.endTime} · {rehearsal.scene}
            </option>
          ))}
        </select>
      </div>
      <button type="button" disabled={!rehearsalId || loading} onClick={() => void preview()}>
        {loading ? 'Loading…' : 'Preview Reminders (No Sending)'}
      </button>
      {error && <p role="alert" style={{ color: '#b42318' }}>{error}</p>}
      {!loading && previews.length === 0 && !error && (
        <p>No preview loaded. Select a rehearsal and click Preview Reminders.</p>
      )}
      {previews.length > 0 && (
        <section aria-label="Reminder previews" style={{ marginTop: 24 }}>
          <h2>Reminder previews ({previews.length})</h2>
          {previews.map(item => (
            <article key={item.memberId} style={{ padding: 16, marginBottom: 12, border: '1px solid #d1d5db', borderRadius: 8 }}>
              <h3>{item.performer}</h3>
              <p><strong>Delivery:</strong> {item.phoneStatus === 'missing_phone' ? 'Missing phone number' : 'Phone number available — preview only'}</p>
              <p>{item.message}</p>
              <small>Not sent</small>
            </article>
          ))}
        </section>
      )}
    </div>
  )
}

export default RemindersPage
