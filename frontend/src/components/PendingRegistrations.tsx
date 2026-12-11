import { useEffect, useRef, useState } from 'react'
import { api } from '../api'

export type ApprovalRole =
  | 'Performer'
  | 'Designer'
  | 'Stage Manager'

export type PendingRegistration = {
  id: string
  name: string
  email: string
  isVerified: boolean
  createdAt: string
}

type PendingRegistrationsProps = {
  onApproved: () => Promise<void>
}

function PendingRegistrations({
  onApproved
}: PendingRegistrationsProps) {
  const [registrations, setRegistrations] =
    useState<PendingRegistration[]>([])

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const [selectedId, setSelectedId] =
    useState<string | null>(null)

  const [role, setRole] =
    useState<ApprovalRole>('Performer')

  const [confirmReject, setConfirmReject] =
    useState(false)

  const selected = registrations.find(
    registration => registration.id === selectedId
  )

  const reviewDialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = reviewDialogRef.current
    if (selected && dialog && !dialog.open) {
      dialog.showModal()
    }
  }, [selected])

  useEffect(() => {
    let cancelled = false

    api<PendingRegistration[]>('/users/pending')
      .then(data => {
        if (!cancelled) setRegistrations(data)
      })
      .catch(error => {
        if (!cancelled) {
          setError(
            error instanceof Error
              ? error.message
              : 'Unable to load pending registrations.'
          )
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [])

  async function refreshRegistrations() {
    setLoading(true)
    setError('')

    try {
      const data = await api<PendingRegistration[]>(
        '/users/pending'
      )

      setRegistrations(data)

      if (!data.some(item => item.id === selectedId)) {
        setSelectedId(null)
        setConfirmReject(false)
      }
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : 'Unable to refresh registrations.'
      )
    } finally {
      setLoading(false)
    }
  }

  function selectRegistration(id: string) {
    if (saving) return

    setSelectedId(id)
    setRole('Performer')
    setConfirmReject(false)
    setError('')
    setMessage('')
  }

  function closeReview() {
    if (saving) return

    setSelectedId(null)
    setConfirmReject(false)
    setError('')
  }

  async function approveRegistration() {
    if (!selected || !selected.isVerified || saving) return

    setSaving(true)
    setError('')
    setMessage('')

    try {
      await api(
        `/users/${selected.id}/approve`,
        'POST',
        { role }
      )

      setRegistrations(previous =>
        previous.filter(item => item.id !== selected.id)
      )

      setMessage(
        `${selected.name} was approved as ${role}.`
      )

      setSelectedId(null)
      setConfirmReject(false)

      await onApproved()
      await refreshRegistrations()
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : 'Unable to approve or refresh the account.'
      )
    } finally {
      setSaving(false)
    }
  }

  async function rejectRegistration() {
    if (!selected || !confirmReject || saving) return

    setSaving(true)
    setError('')
    setMessage('')

    try {
      await api(
        `/users/${selected.id}/reject`,
        'POST'
      )

      setRegistrations(previous =>
        previous.filter(item => item.id !== selected.id)
      )

      setMessage(
        `${selected.name}'s registration was rejected.`
      )

      setSelectedId(null)
      setConfirmReject(false)

      await refreshRegistrations()
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : 'Unable to reject the registration.'
      )
    } finally {
      setSaving(false)
    }
  }

  function formatDate(value: string) {
    const date = new Date(value)

    return Number.isNaN(date.getTime())
      ? 'Date unavailable'
      : date.toLocaleDateString()
  }

  return (
    <section className="user-management-panel pending-registrations">
      <div className="user-management-panel-heading">
        <div>
          <h2>Pending Registrations</h2>
          <p>
            Review new account requests before granting access.
          </p>
        </div>

        <span className="user-management-count">
          {loading ? 'Loading...' : `${registrations.length} pending`}
        </span>
      </div>

      <div className="pending-registration-toolbar">
        <button
          type="button"
          className="pending-secondary-button"
          onClick={refreshRegistrations}
          disabled={loading || saving}
        >
          Refresh
        </button>
      </div>

      {error && !selected && (
        <div className="pending-error" role="alert">
          {error}
        </div>
      )}

      {message && (
        <div className="pending-success" role="status">
          {message}
        </div>
      )}

      {loading ? (
        <div className="user-management-empty">
          Loading pending registrations...
        </div>
      ) : registrations.length === 0 ? (
        <div className="user-management-empty">
          {error
            ? 'Registration information is unavailable.'
            : 'No pending registrations.'}
        </div>
      ) : (
        <div className="pending-registration-list">
          {registrations.map(registration => (
            <div
              className="pending-registration-row"
              key={registration.id}
            >
              <span className="user-management-avatar">
                {registration.name.charAt(0).toUpperCase()}
              </span>

              <div className="pending-registration-info">
                <strong>{registration.name}</strong>
                <span>{registration.email}</span>
                <small>
                  Registered {formatDate(registration.createdAt)}
                </small>
              </div>

              <span
                className={
                  registration.isVerified
                    ? 'pending-status verified'
                    : 'pending-status unverified'
                }
              >
                {registration.isVerified
                  ? 'Verified'
                  : 'Unverified'}
              </span>

              <button
                type="button"
                className="pending-secondary-button"
                onClick={() => selectRegistration(registration.id)}
                disabled={saving}
              >
                Review
              </button>
            </div>
          ))}
        </div>
      )}

      {selected && (
        <dialog
          ref={reviewDialogRef}
          className="pending-review-panel pending-review-modal"
          aria-label="Review registration"
          onCancel={event => {
            event.preventDefault()
            closeReview()
          }}
        >
          <div className="user-management-panel-heading">
            <div>
              <h2>Review Registration</h2>
              <p>{selected.name}</p>
            </div>

            <button
              type="button"
              className="pending-secondary-button"
              onClick={closeReview}
              disabled={saving}
            >
              Close
            </button>
          </div>

          <div className="pending-review-details">
            <div>
              <span>Email Address</span>
              <strong>{selected.email}</strong>
            </div>

            <div>
              <span>Email Verification</span>
              <strong>
                {selected.isVerified
                  ? 'Verified'
                  : 'Not verified'}
              </strong>
            </div>

            <div>
              <span>Registration Date</span>
              <strong>{formatDate(selected.createdAt)}</strong>
            </div>
          </div>

          {!selected.isVerified && (
            <div className="pending-notice">
              This account must verify its email address
              before it can be approved.
            </div>
          )}

          {error && (
            <div className="pending-error" role="alert">
              {error}
            </div>
          )}

          <div className="pending-role-field">
            <label htmlFor="registration-role">
              Assign Role
            </label>

            <select
              id="registration-role"
              value={role}
              disabled={saving || confirmReject}
              onChange={event =>
                setRole(event.target.value as ApprovalRole)
              }
            >
              <option value="Performer">Performer</option>
              <option value="Designer">Designer</option>
              <option value="Stage Manager">Stage Manager</option>
            </select>
          </div>

          {confirmReject ? (
            <div className="pending-reject-confirmation">
              <strong>Reject this registration?</strong>

              <p>
                This account will not receive access to Stage Hub.
              </p>

              <div className="pending-review-actions">
                <button
                  type="button"
                  className="pending-secondary-button"
                  disabled={saving}
                  onClick={() => setConfirmReject(false)}
                >
                  Cancel
                </button>

                <button
                  type="button"
                  className="pending-reject-button"
                  disabled={saving}
                  onClick={rejectRegistration}
                >
                  {saving ? 'Rejecting...' : 'Confirm Rejection'}
                </button>
              </div>
            </div>
          ) : (
            <div className="pending-review-actions">
              <button
                type="button"
                className="pending-reject-button"
                disabled={saving}
                onClick={() => setConfirmReject(true)}
              >
                Reject
              </button>

              <button
                type="button"
                className="pending-approve-button"
                disabled={
                  saving || loading || !selected.isVerified
                }
                onClick={approveRegistration}
              >
                {saving ? 'Approving...' : 'Approve Account'}
              </button>
            </div>
          )}
        </dialog>
      )}
    </section>
  )
}

export default PendingRegistrations
