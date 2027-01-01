import { WorkspaceBanner } from './workspaceBanner'
import { createContext, useContext, useState, useEffect, type FormEvent, type ReactNode } from 'react'
import {
  Check,
  ChevronLeft,
  ChevronRight,
  Copy,
  KeyRound,
  RefreshCw,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Stethoscope,
  UserPlus,
  UserRoundCheck,
  UserRoundX,
  Users,
} from 'lucide-react'
import { api, Dialog, ErrorLine, errorText, Loading, Select, Spinner, Title } from './common'
import './admin.css'

export const AdminContext = createContext<{
  data: { user: string }
  path: string
  notify: (message: string) => void
}>(null!)
const useApp = () => useContext(AdminContext)
type Role = 'doctor' | 'admin'
type Account = {
  user: string
  role: Role
  enabled: boolean
  reset: boolean
  canReissue: boolean
  lastLogin: string | null
}
type AuditEvent = { time: string; actor: string; action: string; record: string }
type Access = 'active' | 'pending' | 'disabled'
type Step = 'create' | 'manage' | 'toggle' | 'role' | 'reset' | 'secret'
const roles = { doctor: 'Doctor', admin: 'Admin' }
const states = { active: 'Active', pending: 'Setup pending', disabled: 'Disabled' }
const events: Record<string, string> = {
  provision: 'Account provisioned',
  login: 'Signed in',
  login_failed: 'Sign-in failed',
  logout: 'Signed out',
  password_changed: 'Password changed',
  account_created: 'Account created',
  account_renamed: 'Account renamed',
  account_disabled: 'Account disabled',
  account_enabled: 'Account enabled',
  role_changed: 'Role changed',
  password_reissued: 'Temporary password reissued',
}
const state = (account: Account): Access =>
  !account.enabled ? 'disabled' : account.reset ? 'pending' : 'active'
const matches = (text: string, query: string) => text.toLowerCase().includes(query.trim().toLowerCase())

function LocalTime({ value }: { value: string | null }) {
  if (!value) return <span className="muted">No sign-in yet</span>
  const date = new Date(value.replace(' ', 'T') + 'Z')
  return (
    <time dateTime={date.toISOString()} title={date.toLocaleString()}>
      {date.toLocaleString('en-GB', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      })}
    </time>
  )
}
function AccessBadge({ account }: { account: Account }) {
  const status = state(account)
  return (
    <span className={'badge access-status ' + status}>
      <i />
      {states[status]}
    </span>
  )
}

function AccountDialog({
  account,
  close,
  updated,
}: {
  account: Account | null
  close: () => void
  updated: () => void
}) {
  const { data, notify } = useApp()
  const [step, go] = useState<Step>(account ? 'manage' : 'create')
  const [name, setName] = useState(account?.user || '')
  const [role, setRole] = useState<Role>('doctor')
  const [busy, lock] = useState(false)
  const [error, fail] = useState('')
  const [password, setPassword] = useState('')
  const [copied, copiedToClipboard] = useState(false)
  const alternate: Role = account?.role === 'admin' ? 'doctor' : 'admin'
  const toggle = account?.enabled ? 'Disable account' : 'Enable account'
  const titles: Record<Step, string> = {
    create: 'Add account',
    manage: 'Manage account',
    secret: 'Temporary password',
    toggle,
    role: 'Change role',
    reset: 'Reissue temporary password',
  }
  function cancel() {
    if (busy) return
    if (step === 'role' || step === 'toggle' || step === 'reset') {
      go('manage')
      fail('')
    } else close()
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy) return
    lock(true)
    fail('')
    try {
      if (step === 'create' || step === 'reset') {
        const result =
          step === 'create'
            ? await api<{ password: string }>('admin/create', { user: name, role }, data.user)
            : await api<{ password: string }>('admin/reset', { user: name }, data.user)
        setPassword(result.password)
        go('secret')
        updated()
      } else if (account && (step === 'toggle' || step === 'role')) {
        const patch = step === 'toggle' ? { enabled: !account.enabled } : { role: alternate }
        await api('admin/update', { user: name, ...patch }, data.user)
        updated()
        notify('Updated ' + name)
        close()
      }
    } catch (e) {
      fail(errorText(e))
    } finally {
      lock(false)
    }
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText(password)
      copiedToClipboard(true)
      fail('')
    } catch {
      fail('Select the temporary password and copy it manually.')
    }
  }
  return (
    <Dialog title={titles[step]} close={cancel}>
      {step === 'secret' ? (
        <>
          <p role="status">
            Give <strong>{name}</strong> this password privately. They must select{' '}
            <strong>{roles[account?.role ?? role]}</strong> and replace the password at first sign-in.
          </p>
          <div className="access-secret">
            <code>{password}</code>
            <button className="btn" onClick={copy}>
              {copied ? <Check /> : <Copy />}
              {copied ? 'Copied' : 'Copy password'}
            </button>
          </div>
          <ErrorLine error={error} />
          <p>
            This password is shown once and expires in seven days. You can reissue it while setup is pending.
          </p>
          <div className="actions">
            <button className="btn primary" onClick={close}>
              Done
            </button>
          </div>
        </>
      ) : step === 'manage' && account ? (
        <>
          <div className="access-person">
            <strong>{name}</strong>
            <span>{roles[account.role]}</span>
            <AccessBadge account={account} />
          </div>
          <div className="access-actions">
            <button onClick={() => go('role')}>
              <ShieldCheck />
              Change role
              <ChevronRight />
            </button>
            {account.canReissue && account.enabled && (
              <button onClick={() => go('reset')}>
                <KeyRound />
                Reissue temporary password
                <ChevronRight />
              </button>
            )}
            <button className={account.enabled ? 'bad' : ''} onClick={() => go('toggle')}>
              {account.enabled ? <UserRoundX /> : <UserRoundCheck />}
              {toggle}
              <ChevronRight />
            </button>
          </div>
          <p>
            {account.reset
              ? 'Setup is pending until the user changes their temporary password.'
              : 'This user has completed setup. Password changes are unavailable here.'}
          </p>
        </>
      ) : (
        <form onSubmit={submit}>
          <fieldset disabled={busy} className="access-form">
            {step === 'create' ? (
              <>
                <label>
                  Username
                  <input
                    data-focus
                    value={name}
                    name="user"
                    autoComplete="off"
                    required
                    minLength={3}
                    maxLength={24}
                    pattern="[A-Za-z0-9]+"
                    title="Use 3 to 24 letters or digits"
                    placeholder="3–24 letters or digits"
                    onChange={(e) => setName(e.target.value)}
                  />
                </label>
                <div className="access-role">
                  <span>Role</span>
                  <Select
                    value={role}
                    label="Role"
                    icon={role === 'doctor' ? <Stethoscope /> : <ShieldCheck />}
                    change={(s) => setRole(s as Role)}
                  >
                    <option value="doctor">Doctor</option>
                    <option value="admin">Admin</option>
                  </Select>
                </div>
                <p>
                  {role === 'doctor'
                    ? 'Doctors can run assessments and manage their own simulated patient records.'
                    : 'Admins can manage accounts and review access events. They cannot open private patient records.'}
                </p>
                <p>The app will generate a temporary password.</p>
              </>
            ) : step === 'toggle' ? (
              <p>
                {account?.enabled ? 'Disable' : 'Enable'} access for <strong>{name}</strong>?{' '}
                {account?.enabled
                  ? 'The user will be signed out. Their saved data will be kept.'
                  : 'The user will be able to sign in again.'}
              </p>
            ) : step === 'role' ? (
              <p>
                Change <strong>{name}</strong> from {roles[account!.role]} to {roles[alternate]}?{' '}
                {alternate === 'admin'
                  ? 'They will gain account management privileges and lose access to their private patient workspace.'
                  : 'They will lose account management privileges and gain a private patient workspace.'}{' '}
                They must sign in again.
              </p>
            ) : (
              <p>
                Replace the temporary password for <strong>{name}</strong>? The previous password will stop
                working.
              </p>
            )}
            <ErrorLine error={error} />
            <div className="actions">
              <button type="button" className="btn" onClick={cancel}>
                Cancel
              </button>
              <button
                type="submit"
                className={'btn ' + (step === 'toggle' && account?.enabled ? 'danger' : 'primary')}
              >
                {busy && <Spinner />}
                {step === 'create' ? 'Create account' : step === 'reset' ? 'Reissue password' : titles[step]}
              </button>
            </div>
          </fieldset>
        </form>
      )}
    </Dialog>
  )
}

function DirectoryList<T>({
  items,
  label,
  header,
  render,
  clear,
}: {
  items: T[]
  label: string
  header: ReactNode
  render: (item: T, i: number) => ReactNode
  clear: () => void
}) {
  const [page, setPage] = useState(0)
  const count = items.length
  const size = 10
  const index = Math.min(page, Math.max(0, Math.ceil(count / size) - 1)),
    start = index * size
  if (!count)
    return (
      <div className="empty">
        <h3>No matching {label}</h3>
        <button className="link" onClick={clear}>
          Clear filters
        </button>
      </div>
    )
  return (
    <>
      <table className="access-table" aria-label={label}>
        <thead>
          <tr>{header}</tr>
        </thead>
        <tbody>{items.slice(start, start + size).map(render)}</tbody>
      </table>
      <div className="line pad pagination">
        <span aria-live="polite">
          {start + 1}–{Math.min(count, start + size)} of {count} {label}
        </span>
        {count > size && (
          <div className="tools">
            <button className="btn" disabled={!index} onClick={() => setPage(index - 1)}>
              <ChevronLeft />
              Previous
            </button>
            <button className="btn" disabled={start + size >= count} onClick={() => setPage(index + 1)}>
              Next
              <ChevronRight />
            </button>
          </div>
        )}
      </div>
    </>
  )
}

function Accounts({ users, manage }: { users: Account[]; manage: (account: Account) => void }) {
  const { data } = useApp()
  const [query, search] = useState('')
  const [filter, setFilter] = useState('')
  const [role, setRole] = useState('')
  const stats = [
    { key: '', label: 'Total accounts', icon: Users, tone: 'violet' },
    { key: 'active', label: 'Active', icon: UserRoundCheck, tone: 'aqua' },
    { key: 'pending', label: 'Setup pending', icon: KeyRound, tone: 'amber' },
    { key: 'disabled', label: 'Disabled', icon: UserRoundX, tone: 'rose' },
  ]
  const matchesList = users.filter(
    (a) => (!filter || state(a) === filter) && (!role || a.role === role) && matches(a.user, query),
  )
  function apply(k: string) {
    setFilter(k)
    search('')
    setRole('')
  }
  return (
    <>
      <div className="stats">
        {stats.map(({ key, label, icon: Icon, tone }) => (
          <button key={key} className="box stat" aria-pressed={filter === key} onClick={() => apply(key)}>
            <span className={'symbol ' + tone}>
              <Icon />
            </span>
            <span>
              <span>{label}</span>
              <strong>{users.filter((a) => !key || state(a) === key).length}</strong>
            </span>
          </button>
        ))}
      </div>
      <section className="box section">
        <div className="line pad access-filters">
          <div className="searchBox">
            <Search />
            <input
              type="search"
              aria-label="Search accounts"
              placeholder="Search by username"
              value={query}
              onChange={(e) => search(e.target.value)}
            />
          </div>
          <Select label="Filter by role" value={role} change={setRole}>
            <option value="">All roles</option>
            <option value="doctor">Doctor</option>
            <option value="admin">Admin</option>
          </Select>
          <Select label="Filter by status" value={filter} change={setFilter}>
            <option value="">All statuses</option>
            {Object.entries(states).map(([key, name]) => (
              <option key={key} value={key}>
                {name}
              </option>
            ))}
          </Select>
        </div>
        <DirectoryList
          key={JSON.stringify([filter, query, role])}
          items={matchesList}
          label="accounts"
          clear={() => apply('')}
          header={
            <>
              <th>Username</th>
              <th>Role</th>
              <th>Status</th>
              <th>Last sign-in</th>
              <th aria-label="Actions" />
            </>
          }
          render={(a) => (
            <tr key={a.user}>
              <td>
                <div className="access-name">
                  <span className="avatar">{a.user[0].toUpperCase()}</span>
                  <strong>{a.user}</strong>
                  {a.user === data.user && <small>You</small>}
                </div>
              </td>
              <td>
                <span className="access-icon">
                  {a.role === 'admin' ? <ShieldCheck /> : <Stethoscope />}
                  {roles[a.role]}
                </span>
              </td>
              <td>
                <AccessBadge account={a} />
              </td>
              <td>
                <span className="access-caption">Last sign-in</span>
                <LocalTime value={a.lastLogin} />
              </td>
              <td>
                {a.user !== data.user && (
                  <button className="btn" aria-label={'Manage ' + a.user} onClick={() => manage(a)}>
                    <SlidersHorizontal />
                    Manage
                  </button>
                )}
              </td>
            </tr>
          )}
        />
      </section>
      <p className="note">
        <ShieldCheck />
        Doctors can access only their own private records. Admins manage accounts and review sign-in activity.
      </p>
    </>
  )
}

function Audit({ log }: { log: AuditEvent[] }) {
  const [query, search] = useState('')
  const [action, set] = useState('')
  const list = log.filter((e) => (!action || e.action === action) && matches(e.actor + ' ' + e.record, query))
  return (
    <section className="box access-log">
      <div className="line pad access-filters">
        <div className="searchBox">
          <Search />
          <input
            type="search"
            aria-label="Search activity by username"
            placeholder="Search by username"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
        </div>
        <Select label="Filter by event" value={action} change={set}>
          <option value="">All events</option>
          {Object.entries(events).map(([key, name]) => (
            <option key={key} value={key}>
              {name}
            </option>
          ))}
        </Select>
      </div>
      {log.length ? (
        <DirectoryList
          key={JSON.stringify([action, query])}
          items={list}
          label="events"
          clear={() => {
            set('')
            search('')
          }}
          header={
            <>
              <th>Local time</th>
              <th>Event</th>
              <th>Actor</th>
              <th>Affected account</th>
            </>
          }
          render={(e, i) => (
            <tr key={i}>
              <td>
                <LocalTime value={e.time} />
              </td>
              <td>
                <strong className={e.action === 'login_failed' ? 'bad' : ''}>
                  {events[e.action] || e.action}
                </strong>
              </td>
              <td>
                <span className="access-caption">Actor</span>
                {e.actor || '—'}
              </td>
              <td>
                <span className="access-caption">Affected account</span>
                {e.record || '—'}
              </td>
            </tr>
          )}
        />
      ) : (
        <div className="empty">
          <p>No account activity recorded yet.</p>
        </div>
      )}
    </section>
  )
}

import { Trends } from './trends'
import { Usability } from './usability'
export function Admin() {
  const { path } = useApp()
  if (path === 'usability') return <Usability />
  return path === 'trends' ? <Trends /> : <Directory />
}
function Directory() {
  const { path } = useApp()
  const audit = path === 'audit'
  const [users, setUsers] = useState<Account[]>()
  const [log, setLog] = useState<AuditEvent[]>()
  const [editing, edit] = useState<Account | null | undefined>()
  const [revision, reload] = useState(0)
  const [error, fail] = useState('')
  const [busy, lock] = useState(true)
  function refresh() {
    reload((i) => i + 1)
  }
  useEffect(() => {
    const abort = new AbortController()
    async function load() {
      lock(true)
      fail('')
      const signal = AbortSignal.any([abort.signal, AbortSignal.timeout(30000)])
      try {
        if (audit) {
          const result = await api<{ events: AuditEvent[] }>('admin/audit', undefined, undefined, signal)
          if (!abort.signal.aborted) setLog(result.events)
        } else {
          const result = await api<{ users: Account[] }>('admin/users', undefined, undefined, signal)
          if (!abort.signal.aborted) setUsers(result.users)
        }
      } catch (e) {
        if (!abort.signal.aborted) fail(errorText(e))
      } finally {
        if (!abort.signal.aborted) lock(false)
      }
    }
    load()
    return () => abort.abort()
  }, [audit, revision])
  const heading = (
    <Title
      title={audit ? 'Access history' : 'User accounts'}
      sub={
        audit
          ? 'The latest 100 sign-in and account events, newest first.'
          : 'Manage doctor and administrator access.'
      }
    >
      <button className="btn" disabled={busy} onClick={refresh}>
        {busy ? <Spinner /> : <RefreshCw />}Refresh
      </button>
      {!audit && (
        <button className="btn primary" onClick={() => edit(null)}>
          <UserPlus />
          Add account
        </button>
      )}
    </Title>
  )
  return (
    <div className="access-ui">
      {audit ? (
        heading
      ) : (
        <WorkspaceBanner role="admin" suspended={editing !== undefined}>
          {heading}
        </WorkspaceBanner>
      )}
      {error ? (
        <div className="box pad">
          <ErrorLine error={error} />
        </div>
      ) : audit && log ? (
        <Audit log={log} />
      ) : !audit && users ? (
        <Accounts users={users} manage={edit} />
      ) : (
        <Loading text={audit ? 'Loading events' : 'Loading accounts'} />
      )}
      {editing !== undefined && (
        <AccountDialog account={editing} close={() => edit(undefined)} updated={refresh} />
      )}
    </div>
  )
}
