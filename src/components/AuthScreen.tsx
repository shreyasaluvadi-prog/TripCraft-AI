
import { useState } from 'react'
import { login, register } from '../services/auth'

type Props = {
  onLogin: (user: {
    id: number
    username: string
    email: string
  }) => void
}

export default function AuthScreen({ onLogin }: Props) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setSuccess('')
    setLoading(true)

    try {
      if (mode === 'register') {
        await register(username.trim(), email.trim(), password)

        setSuccess('Account created! Logging you in...')
        const user = await login(username.trim(), password)
        onLogin(user)
      } else {
        const user = await login(username.trim(), password)
        onLogin(user)
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Something went wrong.'
      )
    } finally {
      setLoading(false)
    }
  }

  function changeMode(nextMode: 'login' | 'register') {
    setMode(nextMode)
    setError('')
    setSuccess('')
  }

  return (
    <main className="auth-page">
      <section className="auth-layout">

        {/* Left travel-inspired section */}
        <div className="auth-visual">
          <div className="auth-visual-glow" />

          <div className="auth-visual-top">
            <div className="brand auth-brand">
              <span className="brand-icon">✳</span>
              <span>TripCraft <b>AI</b></span>
            </div>

            <span className="auth-edition">
              YOUR PERSONAL TRAVEL COMPANION
            </span>
          </div>

          <div className="auth-visual-content">
            <span className="auth-visual-eyebrow">
              YOUR NEXT STORY STARTS HERE
            </span>

            <h1>
              Every journey
              <br />
              begins with a
              <br />
              <span>little wonder.</span>
            </h1>

            <p>
              Discover new places, plan memorable experiences
              and make every journey meaningful with TripCraft AI.
            </p>

            <div className="auth-travel-art" aria-hidden="true">
              <div className="auth-art-sun" />
              <div className="auth-art-mountain mountain-back" />
              <div className="auth-art-mountain mountain-front" />
              <div className="auth-art-path" />
              <span className="auth-art-star star-one">✦</span>
              <span className="auth-art-star star-two">✧</span>
              <span className="auth-art-label">GO SOMEWHERE WONDERFUL</span>
            </div>
          </div>

          <div className="auth-visual-footer">
            <span>✦ Explore more</span>
            <span>✦ Plan smarter</span>
            <span>✦ Travel better</span>
          </div>
        </div>

        {/* Right authentication section */}
        <div className="auth-form-side">
          <div className="auth-form-container">

            <div className="auth-mobile-brand">
              <span className="brand-icon">✳</span>
              <span>TripCraft <b>AI</b></span>
            </div>

            <span className="eyebrow">
              {mode === 'login' ? 'WELCOME BACK' : 'JOIN THE JOURNEY'}
            </span>

            <h2>
              {mode === 'login'
                ? 'Welcome back.'
                : 'Create your account.'}
            </h2>

            <p className="auth-description">
              {mode === 'login'
                ? 'Log in to continue planning your next adventure.'
                : 'Your next adventure is just a few steps away.'}
            </p>

            <div className="auth-tabs">
              <button
                type="button"
                className={mode === 'login' ? 'selected' : ''}
                aria-pressed={mode === 'login'}
                onClick={() => changeMode('login')}
              >
                Login
              </button>

              <button
                type="button"
                className={mode === 'register' ? 'selected' : ''}
                aria-pressed={mode === 'register'}
                onClick={() => changeMode('register')}
              >
                Create account
              </button>
            </div>

            <form className="auth-form" onSubmit={handleSubmit}>
              <label htmlFor="auth-username">Username</label>
              <input
                id="auth-username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter your username"
                autoComplete="username"
                required
              />

              {mode === 'register' && (
                <>
                  <label htmlFor="auth-email">Email address</label>
                  <input
                    id="auth-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="Enter your email address"
                    autoComplete="email"
                    required
                  />
                </>
              )}

              <label htmlFor="auth-password">Password</label>
              <input
                id="auth-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                autoComplete={
                  mode === 'login' ? 'current-password' : 'new-password'
                }
                minLength={8}
                required
              />

              {error && (
                <p className="auth-error" role="alert">
                  {error}
                </p>
              )}

              {success && (
                <p className="auth-success" role="status">
                  {success}
                </p>
              )}

              <button
                className="plan-button auth-submit"
                type="submit"
                disabled={loading}
              >
                {loading
                  ? 'Please wait...'
                  : mode === 'login'
                    ? 'Login to TripCraft →'
                    : 'Create my account →'}
              </button>
            </form>

            <p className="auth-switch">
              {mode === 'login'
                ? "Don't have an account?"
                : 'Already have an account?'}
              {' '}
              <button
                type="button"
                onClick={() =>
                  changeMode(mode === 'login' ? 'register' : 'login')
                }
              >
                {mode === 'login' ? 'Register' : 'Login'}
              </button>
            </p>

            <div className="auth-security-note">
              <span>✧</span>
              Your travel planning space, all in one place.
            </div>

          </div>
        </div>

      </section>
    </main>
  )
}
