
import { useEffect, useRef, useState } from 'react'
import type { UserRole } from '../types/permissions'

export type NewUser = {
  name: string
  email: string
  password: string
  role: UserRole
}

type AddUserFormProps = {
  onCreate: (user: NewUser) => Promise<boolean>
  onCancel: () => void
}

function AddUserForm({ onCreate, onCancel }: AddUserFormProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [role, setRole] = useState<UserRole>('Performer')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const dialog = dialogRef.current
    const previousOverflow = document.body.style.overflow

    dialog?.showModal()
    document.body.style.overflow = 'hidden'

    return () => {
      dialog?.close()
      document.body.style.overflow = previousOverflow
    }
  }, [])

  async function handleSubmit(
    event: React.SubmitEvent<HTMLFormElement>
  ) {
    event.preventDefault()

    if (saving) return

    setError('')

    if (!name.trim()) {
      setError('Please enter a full name.')
      return
    }

    if (password.length < 12) {
      setError('Password must contain at least 12 characters.')
      return
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setSaving(true)

    try {
      const created = await onCreate({
        name: name.trim(),
        email: email.trim().toLowerCase(),
        password,
        role
      })

      if (created) {
        onCancel()
      } else {
        setError('Account creation failed. Please review the server message.')
      }
    } catch {
      setError('Unable to create the account.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="add-user-modal"
      aria-labelledby="add-user-title"
      onCancel={event => {
        event.preventDefault()

        if (!saving) {
          onCancel()
        }
      }}
    >
      <div className="add-user-modal-header">
        <div>
          <h2 id="add-user-title">Create User Account</h2>
          <p>Add a new account and assign its initial role.</p>
        </div>

        <button
          type="button"
          className="add-user-close"
          aria-label="Close account creation"
          onClick={onCancel}
          disabled={saving}
        >
          ×
        </button>
      </div>

      <form className="add-user-form" onSubmit={handleSubmit}>
        <fieldset disabled={saving}>
          <div className="add-user-fields">
            <div className="add-user-field">
              <label htmlFor="new-user-name">Full Name</label>

              <input
                id="new-user-name"
                type="text"
                value={name}
                onChange={event => setName(event.target.value)}
                placeholder="Enter full name"
                maxLength={100}
                autoComplete="off"
                required
              />
            </div>

            <div className="add-user-field">
              <label htmlFor="new-user-email">Email Address</label>

              <input
                id="new-user-email"
                type="email"
                value={email}
                onChange={event => setEmail(event.target.value)}
                placeholder="Enter email address"
                autoComplete="off"
                required
              />
            </div>

            <div className="add-user-field">
              <label htmlFor="new-user-password">
                Initial Password
              </label>

              <input
                id="new-user-password"
                type="password"
                value={password}
                onChange={event => setPassword(event.target.value)}
                placeholder="Minimum 12 characters"
                minLength={12}
                maxLength={128}
                autoComplete="new-password"
                required
              />
            </div>

            <div className="add-user-field">
              <label htmlFor="new-user-confirm">
                Confirm Password
              </label>

              <input
                id="new-user-confirm"
                type="password"
                value={confirmPassword}
                onChange={event =>
                  setConfirmPassword(event.target.value)
                }
                placeholder="Confirm password"
                maxLength={128}
                autoComplete="new-password"
                required
              />
            </div>

            <div className="add-user-field">
              <label htmlFor="new-user-role">Assigned Role</label>

              <select
                id="new-user-role"
                value={role}
                onChange={event =>
                  setRole(event.target.value as UserRole)
                }
              >
                <option value="Performer">Performer</option>
                <option value="Designer">Designer</option>
                <option value="Stage Manager">Stage Manager</option>
                <option value="Administrator">Administrator</option>
              </select>
            </div>
          </div>

          <div className="add-user-note">
            {role === 'Administrator'
              ? 'Administrators have system-wide administrative privileges.'
              : 'The account will receive the default permissions for its assigned role.'}
          </div>

          {error && (
            <div className="add-user-error" role="alert">
              {error}
            </div>
          )}

          <div className="add-user-actions">
            <button
              type="button"
              className="add-user-cancel"
              onClick={onCancel}
            >
              Cancel
            </button>

            <button type="submit" className="add-user-button">
              {saving ? 'Creating Account...' : 'Create Account'}
            </button>
          </div>
        </fieldset>
      </form>
    </dialog>
  )
}

export default AddUserForm
