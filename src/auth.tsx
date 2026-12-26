import { useState, useEffect, type FormEvent, type ReactNode } from 'react'
import {
  ArrowRight,
  ShieldCheck,
  Stethoscope,
  LockKeyhole,
  UserRound,
  Eye,
  EyeOff,
  FlaskConical,
  ChevronDown,
} from 'lucide-react'
import { siteName, api, Dialog, Empty, ErrorLine, errorText, Loading, Spinner, store } from './common'
import './auth.css'
import { Illustration } from './illustration'

export type Role = 'doctor' | 'admin'
export type Account = { user: string; role: Role; reset: boolean }
type Session = Account | { user: null; role: null; reset: false }
const clearLocal = () => {
  for (const key of [
    'draft',
    'preview',
    'mine',
    'library',
    'q',
    'filter',
    'sort',
    'page',
    'model',
    'principal',
  ])
    store(key)
}
function broadcast() {
  try {
    localStorage.setItem('bondam-session', crypto.randomUUID())
  } catch {}
}
export async function logout() {
  await api('account/logout', {})
  clearLocal()
  broadcast()
  history.replaceState(null, '', location.pathname)
  location.reload()
}
function Secret({
  label,
  name,
  placeholder,
  min = 1,
}: {
  label: string
  name: string
  placeholder: string
  min?: number
}) {
  const [show, toggle] = useState(false)
  const fresh = name !== 'current' && min > 1
  return (
    <label>
      {label}
      <span className="credential">
        <LockKeyhole />
        <input
          aria-label={label}
          name={name}
          autoComplete={fresh ? 'new-password' : 'current-password'}
          required
          minLength={min}
          maxLength={128}
          type={show ? 'text' : 'password'}
          placeholder={placeholder}
        />
        <button
          type="button"
          className="iconBtn"
          aria-label={(show ? 'Hide ' : 'Show ') + label.toLowerCase()}
          onClick={() => toggle(!show)}
        >
          {show ? <EyeOff /> : <Eye />}
        </button>
      </span>
    </label>
  )
}
function Password({
  secret,
  done,
  cancel,
}: {
  secret?: string
  done: (a: Account) => void
  cancel?: () => void
}) {
  const [busy, lock] = useState(false),
    [error, fail] = useState('')
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    fail('')
    const values = new FormData(e.currentTarget)
    const password = values.get('password'),
      current = secret || values.get('current')
    if (password !== values.get('confirm')) return fail('The passwords do not match.')
    if (password === current) return fail('Choose a different password.')
    lock(true)
    try {
      done(await api<Account>('account/password', { current, password }))
    } catch (e) {
      fail(errorText(e))
      lock(false)
    }
  }
  return (
    <form onSubmit={submit}>
      <fieldset disabled={busy} className="loginFields">
        {!secret && (
          <Secret label="Current password" name="current" placeholder="Enter your current password" />
        )}
        <Secret label="New password" name="password" min={12} placeholder="At least 12 characters" />
        <Secret label="Confirm password" name="confirm" min={12} placeholder="Repeat your new password" />
        <ErrorLine error={error} />
        <button className="btn primary" type="submit">
          {cancel ? 'Change password' : 'Set password'}
          {busy ? <Spinner /> : <ArrowRight />}
        </button>
        <button
          className="link"
          type="button"
          onClick={cancel || (() => logout().catch((e) => fail(errorText(e))))}
        >
          {cancel ? 'Cancel' : 'Back to sign in'}
        </button>
      </fieldset>
    </form>
  )
}
export function PasswordDialog({ close, notify }: { close: () => void; notify: (s: string) => void }) {
  return (
    <Dialog close={close} title="Change password">
      <p>Choose a unique password with at least 12 characters. Other sessions will be signed out.</p>
      <Password
        cancel={close}
        done={() => {
          broadcast()
          close()
          notify('Password updated')
        }}
      />
    </Dialog>
  )
}
function Login({ initial }: { initial: Session }) {
  const [role, set] = useState<Role>(initial.role || 'doctor')
  const [account, reset] = useState<Session>(initial)
  const [temporary, remember] = useState('')
  const [busy, lock] = useState(false),
    [error, fail] = useState('')
  function enter(a: Account) {
    clearLocal()
    broadcast()
    history.replaceState(null, '', a.role === 'admin' ? '#admin' : '#dashboard')
    location.reload()
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    lock(true)
    fail('')
    const fields = new FormData(e.currentTarget)
    const password = String(fields.get('password'))
    try {
      const profile = await api<Account>('account/login', {
        role,
        user: String(fields.get('user')).trim(),
        password,
      })
      if (profile.reset) {
        remember(password)
        reset(profile)
        lock(false)
      } else enter(profile)
    } catch (e) {
      fail(errorText(e))
      lock(false)
    }
  }
  useEffect(() => {
    document.title = siteName + (account.reset ? ' · Set password' : ' · Sign in')
  }, [account.reset])
  return (
    <main className="accessGate">
      <section className="identityPanel">
        <div className="brand">
          <img src="/static/mark.svg" width="42" height="42" alt="" />
          <strong>{siteName}</strong>
        </div>
        <Illustration submitting={busy} />
        <div className="product">
          <h2>Understand each prediction</h2>
          <p>Explore CTG predictions and understand which features influence each result.</p>
        </div>
        <div className="footnote">
          <FlaskConical />
          Research only · Use simulated data
        </div>
      </section>
      <section className="loginPanel">
        <div className="loginContent">
          {account.reset ? (
            <>
              <h1>Set your password</h1>
              <p>
                Welcome, <b>{account.user}</b>. Replace your temporary password to open the {role} workspace.
              </p>
              <Password secret={temporary} done={enter} />
            </>
          ) : (
            <>
              <h1>Sign in</h1>
              <p>Select your role and enter your account details.</p>
              <form onSubmit={submit}>
                <fieldset disabled={busy} className="loginFields">
                  <div className="roles" role="group" aria-label="Account role">
                    <button
                      type="button"
                      aria-pressed={role === 'doctor'}
                      onClick={() => {
                        set('doctor')
                        fail('')
                      }}
                    >
                      <Stethoscope />
                      Doctor
                    </button>
                    <button
                      type="button"
                      aria-pressed={role === 'admin'}
                      onClick={() => {
                        set('admin')
                        fail('')
                      }}
                    >
                      <ShieldCheck />
                      Admin
                    </button>
                  </div>
                  <label>
                    Username
                    <span className="credential">
                      <UserRound />
                      <input
                        name="user"
                        autoCapitalize="none"
                        autoComplete="username"
                        required
                        maxLength={24}
                        placeholder="Enter your username"
                      />
                    </span>
                  </label>
                  <Secret label="Password" name="password" placeholder="Enter your password" />
                  <ErrorLine error={error} />
                  <button type="submit" className="btn primary">
                    Sign in {busy ? <Spinner /> : <ArrowRight />}
                  </button>
                </fieldset>
              </form>
              <details className="accessHelp">
                <summary>
                  Need help signing in?
                  <ChevronDown />
                </summary>
                <p>
                  {role === 'admin'
                    ? 'Use the administrator credentials provided by the local operator.'
                    : 'Ask your administrator for a doctor account.'}{' '}
                  Temporary passwords expire after seven days. Contact the local operator to recover an
                  activated account.
                </p>
              </details>
            </>
          )}
        </div>
        <div className="privacy">
          <ShieldCheck />
          Restricted access · Research use only
        </div>
      </section>
    </main>
  )
}
export function Gate({ children }: { children: (user: Account) => ReactNode }) {
  const [session, set] = useState<Session>()
  const [error, fail] = useState('')
  useEffect(() => {
    let active = true
    const load = async () => {
      try {
        const profile = await api<Session>('account/session')
        if (!active) return
        if (!profile.user || profile.reset) clearLocal()
        set(profile)
      } catch (e) {
        if (active) fail(errorText(e))
      }
    }
    load()
    return () => {
      active = false
    }
  }, [])
  useEffect(() => {
    if (!session) return
    const reload = () => {
      clearLocal()
      location.reload()
    }
    const storage = (e: StorageEvent) => {
      if (e.key === 'bondam-session') reload()
    }
    const verify = async () => {
      if (document.hidden || !session.user) return
      try {
        const now = await api<Session>('account/session')
        if (now.user !== session.user || now.role !== session.role || now.reset !== session.reset) reload()
      } catch {
        fail('Cannot verify your session. Reconnect to continue.')
      }
    }
    const restore = (e: PageTransitionEvent) => {
      if (e.persisted) reload()
    }
    const timer = setInterval(verify, 20000)
    window.addEventListener('storage', storage)
    window.addEventListener('pageshow', restore)
    window.addEventListener('bondam-expired', reload)
    document.addEventListener('visibilitychange', verify)
    return () => {
      clearInterval(timer)
      window.removeEventListener('storage', storage)
      window.removeEventListener('pageshow', restore)
      window.removeEventListener('bondam-expired', reload)
      document.removeEventListener('visibilitychange', verify)
    }
  }, [session])
  if (error)
    return (
      <div className="startup box">
        <Empty title="Workspace offline" text={error}>
          <button className="btn primary" onClick={() => location.reload()}>
            Retry connection
          </button>
        </Empty>
      </div>
    )
  if (!session) return <Loading text="Checking access" />
  if (!session.user || session.reset) return <Login initial={session} />
  return children(session as Account)
}
