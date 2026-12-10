import '../styles/Login.css'
import { useState } from 'react'

type LoginPageProps = {
  onLogin: (email: string, password: string) => void
  onRegister: () => void
}

function LoginPage({ onLogin, onRegister }: LoginPageProps) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  function handleSubmit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    onLogin(email.trim().toLowerCase(), password)
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-header">
          <h1>Stage Hub</h1>
          <p>Stevens Performing Arts Center</p>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="login-field">
            <label htmlFor="email">Email</label>

            <input
              id="email"
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={event => setEmail(event.target.value)}
              autoComplete="email"
              required
            />
          </div>

          <div className="login-field">
            <label htmlFor="password">Password</label>

            <input
              id="password"
              type="password"
              placeholder="Enter your password"
              value={password}
              onChange={event => setPassword(event.target.value)}
              autoComplete="current-password"
              required
            />
          </div>

          <button type="submit" className="login-button">
            Sign In
          </button>
        </form>

        <div className="login-divider">
          <span>New to Stage Hub?</span>
        </div>

        <button
          type="button"
          className="login-secondary-button"
          onClick={onRegister}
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