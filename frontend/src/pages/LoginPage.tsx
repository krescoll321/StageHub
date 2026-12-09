
import '../styles/Login.css'
import { useRef, useState } from 'react'

type LoginPageProps = {
  onLogin: (email: string, password: string) => Promise<void>
  onRegister: () => void
}

function LoginPage({ onLogin, onRegister }: LoginPageProps) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const submittingRef = useRef(false)

  async function handleSubmit(
    event: React.SubmitEvent<HTMLFormElement>
  ) {
    event.preventDefault()

    if (submittingRef.current) return

    setError('')

    const normalizedEmail = email.trim().toLowerCase()

    if (!normalizedEmail || !password) {
      setError('Please enter your email and password.')
      return
    }

    submittingRef.current = true
    setSubmitting(true)

    try {
      await onLogin(normalizedEmail, password)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to sign in. Please try again.'
      )
    } finally {
      submittingRef.current = false
      setSubmitting(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-header">
          <span className="login-brand">ISU THEATRE</span>
          <h1>Stage Hub</h1>
          <p>Stevens Performing Arts Center</p>
        </div>

        <div className="register-heading">
          <h2>Welcome Back</h2>
          <p>Sign in to your production workspace.</p>
        </div>

        {error && (
          <div className="register-error" role="alert">
            {error}
          </div>
        )}

        <form
          onSubmit={handleSubmit}
          aria-busy={submitting}
        >
          <fieldset
            className="register-fields"
            disabled={submitting}
          >
            <div className="login-field">
              <label htmlFor="email">Email Address</label>

              <input
                id="email"
                type="email"
                placeholder="Enter your email"
                value={email}
                onChange={event => {
                  setEmail(event.target.value)
                  setError('')
                }}
                autoComplete="username"
                required
              />
            </div>

            <div className="login-field">
              <label htmlFor="password">Password</label>

              <div className="login-password-wrapper">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="Enter your password"
                  value={password}
                  onChange={event => {
                    setPassword(event.target.value)
                    setError('')
                  }}
                  autoComplete="current-password"
                  required
                />

                <button
                  type="button"
                  className="login-password-toggle"
                  onClick={() => setShowPassword(value => !value)}
                  aria-label={
                    showPassword
                      ? 'Hide password'
                      : 'Show password'
                  }
                >
                  {showPassword ? 'Hide' : 'Show'}
                </button>
              </div>
            </div>

            <button
              type="submit"
              className="login-button"
              disabled={submitting}
            >
              {submitting && (
                <span
                  className="login-spinner"
                  aria-hidden="true"
                />
              )}

              {submitting ? 'Signing In...' : 'Sign In'}
            </button>
          </fieldset>
        </form>

        <div className="login-divider">
          <span>New to Stage Hub?</span>
        </div>

        <button
          type="button"
          className="login-secondary-button"
          onClick={onRegister}
          disabled={submitting}
        >
          Create Account
        </button>

        <p className="login-footer">
          Stage Hub Rehearsal Management
        </p>
      </div>
    </div>
  )
}

export default LoginPage
