import { createRoot } from 'react-dom/client'
import { useState, useEffect, useRef, useCallback, useMemo } from 'react'
import {
  BookOpen,
  ListChecks,
  ClipboardCheck,
  ChartNoAxesCombined,
  FlaskConical,
  LayoutDashboard,
  KeyRound,
  FileClock,
  UsersRound,
  PanelLeft,
  Menu,
  Search,
  Layers,
  Users,
  ClipboardList,
  CircleHelp,
  LogOut,
  ArrowUpRight,
  ShieldCheck,
  X,
} from 'lucide-react'
import {
  api,
  siteName,
  Context,
  useApp,
  read,
  store,
  go,
  errorText,
  Confirm,
  Dialog,
  Select,
  models,
  Badge,
  Loading,
  Empty,
  type Model,
  type Data,
} from './common'
import { Dashboard, Library } from './overview'
import { ReviewDesk } from './reviewDesk'
import { Patients } from './patients'
import { Editor, Detail } from './assessment'
import { Research, Guide } from './research'
import './style.css'
import { Admin, AdminContext } from './admin'
import { Gate, PasswordDialog, logout, type Account } from './auth'

const sections = [
  {
    title: 'Workspace',
    items: [
      ['dashboard', 'Dashboard', LayoutDashboard],
      ['cases', 'Assessments', ClipboardList],
      ['patients', 'Patients', Users],
      ['reviews', 'Review desk', ListChecks],
    ],
  },
  {
    title: 'Research',
    items: [
      ['model', 'Model results', ChartNoAxesCombined],
      ['features', 'Feature guide', BookOpen],
    ],
  },
] as const
const management = [
  {
    title: 'Administration',
    items: [
      ['admin', 'Accounts', UsersRound],
      ['audit', 'Access log', FileClock],
      ['trends', 'Hospital trends', ChartNoAxesCombined],
      ['usability', 'Usability study', ClipboardCheck],
    ],
  },
] as const
const currentPath = () => location.hash.slice(1) || 'dashboard'
function Navigation({
  close,
  help,
  password,
  admin,
  path,
}: {
  close: () => void
  help: () => void
  password: () => void
  admin: boolean
  path: string
}) {
  const first = path.split('/')[0]
  const here = first.startsWith('PT-')
    ? 'patients'
    : ['new', 'result', 'edit'].includes(first) || /^(CTG|MY)-/.test(first)
      ? 'cases'
      : first
  return (
    <>
      <div className="line brandLine">
        <a onClick={close} className="brand" aria-label={siteName} href={admin ? '#admin' : '#dashboard'}>
          <img src="/static/mark.svg" width="38" height="38" alt="" />
          <strong>{siteName}</strong>
        </a>
        <button className="iconBtn mobile" onClick={close} aria-label="Close navigation">
          <X />
        </button>
      </div>
      <nav aria-label="Main">
        {(admin ? management : sections).map((section) => (
          <div key={section.title}>
            <div className="kicker">{section.title}</div>
            {section.items.map(([id, name, Icon]) => (
              <a
                onClick={close}
                key={id}
                aria-current={here === id ? 'page' : undefined}
                href={'#' + id}
                title={name}
              >
                <Icon />
                <span>{name}</span>
              </a>
            ))}
          </div>
        ))}
      </nav>
      <div className="sideFoot">
        <button className="help" onClick={password} title="Change password">
          <KeyRound />
          <span>Change password</span>
        </button>
        {!admin && (
          <button className="help" onClick={help} title="Help & shortcuts">
            <CircleHelp />
            <span>Help & shortcuts</span>
          </button>
        )}
        <div className="notice">
          <div>
            <FlaskConical />
            Research only
          </div>
          <p>Use simulated data only. Not for clinical decisions.</p>
          <svg aria-hidden="true" viewBox="0 0 200 54" preserveAspectRatio="none">
            {Array.from({ length: 16 }, (_, i) => (
              <path
                key={i}
                d={`M-5 ${14 + i * 3} Q47 ${72 - i * 2} 105 ${30 + i * 0.9} T210 ${12 + i * 3}`}
                stroke="currentColor"
                strokeWidth=".8"
                fill="none"
              />
            ))}
          </svg>
        </div>
      </div>
    </>
  )
}
function Finder({ close }: { close: () => void }) {
  const { data } = useApp()
  const [q, search] = useState('')
  const term = q.toUpperCase().trim()
  const matches = Object.keys(data.rows)
    .filter((k) => k.includes(term))
    .sort((a, b) => Number(b.startsWith('MY')) - Number(a.startsWith('MY')))
    .slice(0, 7)
  const profiles = Object.keys(data.patients)
    .filter((k) => k.includes(term))
    .slice(0, 4)
  const items = [...profiles, ...matches]
  const [index, set] = useState(0)
  return (
    <Dialog title="Find a record" close={close} wide>
      <div className="searchBox">
        <Search />
        <input
          aria-label="Search by ID"
          data-focus
          placeholder="Enter an assessment or patient ID"
          value={q}
          onChange={(e) => {
            search(e.target.value)
            set(0)
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && items[index]) {
              go(items[index])
              close()
            }
            if (['ArrowUp', 'ArrowDown'].includes(e.key) && items.length) {
              e.preventDefault()
              set((index + (e.key === 'ArrowUp' ? -1 : 1) + items.length) % items.length)
            }
          }}
        />
      </div>
      <div className="finder">
        {items.map((id, i) => (
          <a
            key={id}
            href={'#' + id}
            className={index === i ? 'chosen' : ''}
            onClick={close}
            onMouseEnter={() => set(i)}
          >
            {data.patients[id] ? <Users /> : <ClipboardList />}
            {id}
            <span className="fill" />
            {data.rows[id] ? <Badge i={data.rows[id].prediction} /> : <small>Simulated patient</small>}
            <ArrowUpRight />
          </a>
        ))}
        {!items.length && <p>No records match this ID.</p>}
      </div>
    </Dialog>
  )
}
function Help({ close }: { close: () => void }) {
  return (
    <Dialog title="Help & shortcuts" close={close} wide>
      <div className="prose">
        <h3>Start an assessment</h3>
        <p>
          Choose New assessment, then load an example, enter all 21 features or import one CSV row. The
          feature guide lists units and accepted ranges.
        </p>
        <h3>Explore your results</h3>
        <p>
          Open an assessment for class scores, explanations and a PDF. Change the top model selector to
          compare the same inputs. Stack v2 adds LIME and a contrasting example.
        </p>
        <h3>Keep simulated cases</h3>
        <p>
          Create simulated patient profiles and save assessments under your account. Only feature values and
          links are saved. Results are recomputed by the selected model. Never enter identifying or clinical
          data.
        </p>
        <h3>Keyboard shortcuts</h3>
        <div className="line">
          Find a record<kbd>Ctrl / ⌘ + K</kbd>
        </div>
        <div className="line">
          New assessment<kbd>Alt + N</kbd>
        </div>
        <div className="line">
          Close dialog<kbd>Esc</kbd>
        </div>
        <p>
          Source ·{' '}
          <a href="https://doi.org/10.24432/C51S4N" target="_blank" rel="noreferrer">
            UCI Cardiotocography ↗
          </a>{' '}
          · Campos & Bernardes, CC BY 4.0
        </p>
      </div>
    </Dialog>
  )
}
function Page() {
  const { path, data, mine } = useApp()
  const [key, param] = path.split('/')
  if (path === 'dashboard') return <Dashboard />
  if (path === 'reviews') return <ReviewDesk />
  if (key === 'reviews' && Object.hasOwn(data.rows, param)) return <Detail fromDesk={param} />
  if (path === 'cases') return <Library key={String(mine)} />
  if (path === 'patients' || Object.hasOwn(data.patients, path)) return <Patients />
  if (path === 'features') return <Guide />
  if (path === 'model') return <Research />
  if (key === 'new' && (!param || Object.hasOwn(data.patients, param))) return <Editor patient={param} />
  if (key === 'edit' && Object.hasOwn(data.rows, param)) return <Editor from={param} />
  if (path === 'result' || Object.hasOwn(data.rows, path)) return <Detail />
  return (
    <div className="box">
      <Empty title="Record unavailable" text="Check the address or sign in to access your saved records.">
        <a className="btn" href="#dashboard">
          Back to dashboard
        </a>
      </Empty>
    </div>
  )
}
function App({ account }: { account: Account }) {
  const admin = account.role === 'admin'
  function route() {
    const path = currentPath()
    const restricted = ['admin', 'audit', 'trends', 'usability'].includes(path)
    if (admin === restricted) return path
    const home = admin ? 'admin' : 'dashboard'
    history.replaceState(null, '', '#' + home)
    return home
  }
  const [view, setView] = useState<{ data: Data; model: Model }>()
  const [path, setPath] = useState(route),
    [modal, open] = useState(''),
    [notice, toast] = useState(''),
    [error, fail] = useState('')
  const [compact, collapse] = useState(read('compact') === 'yes'),
    [pending, wait] = useState(false)
  const [privateMode, scope] = useState(read('mine') === 'yes')
  const request = useRef(0),
    timer = useRef(0),
    drawer = useRef<HTMLDialogElement>(null)
  const model = view?.model ?? (read('model') === 'stack' ? 'stack' : 'cat')
  const data = view?.data
  const mine = !!data?.user && privateMode
  const entries = useMemo(
    () => (data ? Object.entries(data.rows).filter(([k]) => k.startsWith('MY') === mine) : []),
    [data, mine],
  )
  const setMine = (v: boolean) => {
    scope(v)
    store('mine', v ? 'yes' : 'no')
  }
  const notify = useCallback((msg: string) => {
    toast(msg)
    clearTimeout(timer.current)
    timer.current = window.setTimeout(() => toast(''), 4000)
  }, [])
  const close = () => open('')
  const refresh = async (next = model) => {
    const id = ++request.current
    wait(true)
    try {
      const nextData = await api<Data>('data?model=' + next)
      if (nextData.user !== account.user || nextData.role !== account.role) {
        location.reload()
        return
      }
      if (request.current === id) {
        setView({ data: nextData, model: next })
        store('model', next)
        if (!nextData.user) setMine(false)
      }
    } finally {
      if (request.current === id) wait(false)
    }
  }
  const load = () => {
    fail('')
    refresh().catch((e) => fail(errorText(e)))
  }
  useEffect(() => {
    if (!admin) load()
    const change = () => {
      setPath(route())
      close()
    }
    const key = (e: KeyboardEvent) => {
      if (admin || document.querySelector('dialog[open]')) return
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        open('search')
      }
      if (e.altKey && e.key.toLowerCase() === 'n') {
        e.preventDefault()
        go('new')
      }
    }
    window.addEventListener('hashchange', change)
    window.addEventListener('keydown', key)
    return () => {
      window.removeEventListener('hashchange', change)
      window.removeEventListener('keydown', key)
    }
  }, [])
  useEffect(() => {
    document.title = siteName + ' · ' + (document.querySelector('h1')?.textContent || 'CTG research')
    document.querySelector('main')?.focus({ preventScroll: true })
    window.scrollTo(0, 0)
  }, [path, !!data])
  useEffect(() => {
    const d = drawer.current
    if (!d) return
    if (modal === 'menu') d.showModal()
    else d.close()
  }, [modal])
  if (!admin && !data)
    return error ? (
      <div className="startup box">
        <Empty title="Workspace offline" text={error}>
          <button className="btn primary" onClick={load}>
            Retry connection
          </button>
        </Empty>
      </div>
    ) : (
      <Loading />
    )
  const navProps = { admin, path, close, help: () => open('help'), password: () => open('password') }
  async function changeModel(next: string) {
    if (pending || next === model) return
    try {
      await refresh(next as Model)
      notify('Using ' + models[next as Model])
    } catch (e) {
      notify(errorText(e))
    }
  }
  const layout = (
    <div className={compact ? 'shell compact' : 'shell'}>
      <a
        className="skip"
        href="#content"
        onClick={(e) => {
          e.preventDefault()
          document.querySelector('main')?.focus()
        }}
      >
        Skip to content
      </a>
      <aside>
        <Navigation {...navProps} />
      </aside>
      <dialog
        className="drawer"
        ref={drawer}
        aria-label="Navigation"
        onCancel={close}
        onClick={(e) => {
          if (e.target === drawer.current) close()
        }}
      >
        <div>
          <Navigation {...navProps} />
        </div>
      </dialog>
      <header>
        <button
          className="iconBtn desktop"
          aria-label={compact ? 'Expand sidebar' : 'Collapse sidebar'}
          onClick={() => {
            store('compact', compact ? 'no' : 'yes')
            collapse(!compact)
          }}
        >
          <PanelLeft />
        </button>
        <button className="iconBtn mobile" aria-label="Open navigation" onClick={() => open('menu')}>
          <Menu />
        </button>
        <a
          className="mobile mobileMark"
          href={admin ? '#admin' : '#dashboard'}
          aria-label={siteName + ' dashboard'}
        >
          <img src="/static/mark.svg" width="29" height="29" alt="" />
          <b>{siteName}</b>
        </a>
        {admin ? (
          <>
            <div className="portalLabel">
              <ShieldCheck />
              Admin
            </div>
            <div className="fill" />
          </>
        ) : (
          <>
            <button
              className="searchLaunch"
              aria-keyshortcuts="Control+k Meta+k"
              onClick={() => open('search')}
            >
              <Search />
              <span>Search records…</span>
              <kbd>Ctrl K</kbd>
            </button>
            <div className="fill" />
            <Select label="Active model" value={model} change={changeModel} icon={<Layers />}>
              {Object.entries(models).map(([k, v]) => (
                <option value={k} key={k}>
                  {v}
                </option>
              ))}
            </Select>
          </>
        )}
        <span className="divider" />
        <div className="account">
          <span className="avatar" aria-hidden="true">
            {account.user[0].toUpperCase()}
          </span>
          <span className="userName">
            <b>{account.user}</b>
            <small>{admin ? 'Admin' : 'Doctor'}</small>
          </span>
          <button
            className="exit"
            aria-label={'Sign out ' + account.user}
            title={'Sign out ' + account.user}
            onClick={() => open('logout')}
          >
            <LogOut />
          </button>
        </div>
        {pending && <div className="busyLine" role="status" aria-label="Updating" />}
      </header>
      <main tabIndex={-1} id="content">
        {admin ? <Admin key={path} /> : <Page key={path} />}
      </main>
      <footer>
        <ShieldCheck />
        Research prototype · For simulated data only. Not for diagnosis or patient care.
      </footer>
      {modal === 'password' && <PasswordDialog close={close} notify={notify} />}
      {modal === 'logout' && (
        <Confirm
          title="Sign out?"
          text="Saved records stay on this server. Unsaved inputs in this browser tab will be cleared."
          close={close}
          label="Sign out"
          danger={false}
          action={logout}
        />
      )}
      {modal === 'help' && <Help close={close} />}
      {modal === 'search' && <Finder close={close} />}
      {notice && (
        <div className="toast" role="status">
          {notice}
          <button aria-label="Dismiss" className="iconBtn" onClick={() => toast('')}>
            <X />
          </button>
        </div>
      )}
    </div>
  )
  if (admin)
    return (
      <AdminContext.Provider value={{ data: { user: account.user }, path, notify }}>
        {layout}
      </AdminContext.Provider>
    )
  if (!data) return null
  return (
    <Context.Provider value={{ data, path, model, entries, mine, setMine, notify, refresh }}>
      {layout}
    </Context.Provider>
  )
}
createRoot(document.getElementById('root')!).render(<Gate>{(account) => <App account={account} />}</Gate>)
