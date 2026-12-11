import { useState } from 'react'
import '../styles/Login.css'

export type RegistrationData = {
  name: string
  email: string
  password: string
}

type RegisterPageProps = {
  onRegister: (data: RegistrationData) => Promise<void>
  onBack: () => void
}

function RegisterPage({
  onRegister,
  onBack
}: RegisterPageProps) {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [success, setSuccess] = useState(false)

  async function handleSubmit(
    event: React.SubmitEvent<HTMLFormElement>
  ) {
    event.preventDefault()

    if (submitting) return

    setError('')

    const normalizedEmail = email.trim().toLowerCase()
    const domain = normalizedEmail.split('@').pop()

    if (!name.trim()) {
      setError('Please enter your full name.')
      return
    }

    if (domain !== 'gmail.com' && domain !== 'isu.edu') {
      setError('Please use a Gmail or ISU email address.')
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

    setSubmitting(true)

    try {
      await onRegister({
        name: name.trim(),
        email: normalizedEmail,
        password
      })

      setPassword('')
      setConfirmPassword('')
      setSuccess(true)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Registration failed. Please try again.'
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-card register-card">
        <div className="login-header">
          <span className='login=brand'>ISU THEATRE</span>
          <h1>Stage Hub</h1>
          <p>Stevens Performing Arts Center</p>
        </div>

        {success ? (
          <div className="registration-success">
            <div className="registration-success-icon">
              ✓
            </div>

            <h2>Registration Submitted</h2>

            <p>
              Your registration has been received successfully.
            </p>

            <p>
              Your account is pending approval. You will be able
              to sign in once the required verification and
              approval steps are complete.
            </p>

            <button
              type="button"
              className="login-button"
              onClick={onBack}
            >
              Return to Sign In
            </button>
          </div>
        ) : (
          <>
            <div className="register-heading">
              <h2>Create Account</h2>
              <p>Join your production team.</p>
            </div>

            {error && (
              <div className="register-error" role="alert">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit}>
              <fieldset
                className="register-fields"
                disabled={submitting}
              >
                <div className="login-field">
                  <label htmlFor="register-name">
                    Full Name
                  </label>

                  <input
                    id="register-name"
                    type="text"
                    placeholder="Enter your full name"
                    value={name}
                    onChange={event => setName(event.target.value)}
                    autoComplete="name"
                    maxLength={100}
                    required
                  />
                </div>

                <div className="login-field">
                  <label htmlFor="register-email">
                    Email Address
                  </label>

                  <input
                    id="register-email"
                    type="email"
                    placeholder="Enter your email"
                    value={email}
                    onChange={event => setEmail(event.target.value)}
                    autoComplete="email"
                    required
                  />

                  <small className="register-hint">
                    Use a Gmail or ISU email address.
                  </small>
                </div>

                <div className="login-field">
                  <label htmlFor="register-password">
                    Password
                  </label>

                  <input
                    id="register-password"
                    type="password"
                    placeholder="Create a password"
                    value={password}
                    onChange={event => setPassword(event.target.value)}
                    autoComplete="new-password"
                    minLength={12}
                    maxLength={128}
                    required
                  />

                  <small className="register-hint">
                    At least 12 characters.
                  </small>
                </div>

                <div className="login-field">
                  <label htmlFor="register-confirm-password">
                    Confirm Password
                  </label>

                  <input
                    id="register-confirm-password"
                    type="password"
                    placeholder="Confirm your password"
                    value={confirmPassword}
                    onChange={event =>
                      setConfirmPassword(event.target.value)
                    }
                    autoComplete="new-password"
                    minLength={12}
                    maxLength={128}
                    required
                  />
                </div>

                <div className="register-notice">
                  New accounts require administrator approval
                  before accessing Stage Hub.
                </div>

                <button
                  type="submit"
                  className="login-button"
                  disabled={submitting}
                >
                  {submitting
                    ? 'Creating Account...'
                    : 'Create Account'}
                </button>
              </fieldset>
            </form>

            <div className="login-divider">
              <span>Already have an account?</span>
            </div>

            <button
              type="button"
              className="login-secondary-button"
              onClick={onBack}
              disabled={submitting}
            >
              Return to Sign In
            </button>
          </>
        )}

        <p className="login-footer">
          Stage Hub Rehearsal Management
        </p>
      </div>
    </div>
  )
}

export default RegisterPage