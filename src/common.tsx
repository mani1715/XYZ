import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { ArrowLeft, ChevronDown, X, AlertCircle, LoaderCircle, FilePlus2, Plus, Download } from 'lucide-react'

export const siteName = 'Fetal Health Risk Assessment'
export type Model = 'cat' | 'stack'
export const models = { cat: 'CatBoost v1', stack: 'Stack v2' }
export const labels = ['Normal', 'Suspect', 'Pathological']
export type Row = {
  values: number[]
  prediction: number
  uncertain: boolean
  confidence: number
  score: number
  pathologyReview: boolean
  pathologyScore: number
  label?: number
  patient?: string | null
  updated?: string
  revision?: number
  reviewed?: string | null
}
export type Patient = { age: number | null; weeks: number | null; created: string }
export type Result = Row & {
  pathologyModel: string
  pathologyCutoff: number
  pathologyShap: NonNullable<Result['indexShap']>
  recommendation: string
  review: string
  modelVersion: string
  ruleVersion: string
  probabilities: number[]
  indexShap?: {
    base: number
    referenceCount: number
    highlights: number[]
    factors: { name: string; indices: number[]; value: string; typical: string; points: number }[]
  }
  effects: number[]
  base: number
  band: string
  steps: { name: string; start: number; end: number }[]
  lime?: { index: number; weight: number }[]
  contrast: number[]
  contrastClass: number
  fidelity: number
}
export type Scores = {
  accuracy: number
  macro: number
  weighted: number
  mcc: number
  balanced: number
  precision: number
  matrix: number[][]
  recall: number[]
  brier: number
  loss: number
  raw_loss: number
  auc: number
}
type Report = { results: Record<string, Scores>; importance: number[][] }
export type Experiment = {
  variant: string
  macro: number
  balanced: number
  pathological: number
  threshold?: number | null
  brier: number
}
export type Data = {
  pathology: { model: string; cutoff: number; target: number }
  user: string
  role: 'doctor'
  cutoff: number
  rows: Record<string, Row>
  patients: Record<string, Patient>
  names: string[]
  keys: string[]
  report: Report & { counts: number[]; development: number; test: number; test_groups: number }
  validation: Report & {
    comparison: { win: number; lose: number; mcnemar: number; wilcoxon: number; interval: number[] }
    ablation: Experiment[]
    preprocessing: Experiment[]
    cv: Record<string, Record<string, number>>
    rho: number
    permutation: number[]
    spread: number[]
  }
}
export type Entry = [string, Row]
export type AppState = {
  data: Data
  model: Model
  path: string
  entries: Entry[]
  mine: boolean
  setMine: (v: boolean) => void
  refresh: () => Promise<void>
  notify: (s: string) => void
}
export const Context = createContext<AppState>(null!)
export const useApp = () => useContext(Context)
export const pct = (v: number) => (100 * v).toFixed(1) + '%'
export const formatDate = (s?: string) =>
  s
    ? new Date(s.replace(' ', 'T') + 'Z').toLocaleDateString('en-GB', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
      })
    : '—'
export const sum = (a: number[]) => a.reduce((x, y) => x + y, 0)
export const average = (a: number[]) => sum(a) / a.length
export const errorText = (e: unknown) => (e instanceof Error ? e.message : 'Please try again.')
const memory = new Map<string, string>()
export function read(k: string) {
  try {
    return sessionStorage.getItem(k) ?? memory.get(k) ?? null
  } catch {
    return memory.get(k) ?? null
  }
}
export function store(k: string, v?: string) {
  if (v === undefined) memory.delete(k)
  else memory.set(k, v)
  try {
    if (v === undefined) sessionStorage.removeItem(k)
    else sessionStorage.setItem(k, v)
  } catch {
    /* private browsing */
  }
}
export function go(path: string, replace = false) {
  if (replace) {
    history.replaceState(null, '', '#' + path)
    window.dispatchEvent(new Event('hashchange'))
  } else location.hash = path
}
export async function api<T>(
  path: string,
  body?: object,
  owner?: string | null,
  signal?: AbortSignal,
): Promise<T> {
  const opts: RequestInit = { cache: 'no-store', signal: signal ?? AbortSignal.timeout(45000) }
  if (body)
    Object.assign(opts, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Bondam': '1',
        ...(owner ? { 'X-Workspace': owner } : {}),
      },
      body: JSON.stringify(body),
    })
  const response = await fetch('/' + path, opts).catch((e) => {
    if (e.name === 'AbortError') throw e
    throw Error('Cannot reach the assessment server. Check the local server and retry.')
  })
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('account/'))
      window.dispatchEvent(new Event('bondam-expired'))
    const info = await response.json().catch(() => null)
    if (info?.error) throw Error(info.error)
    throw Error(
      (
        {
          400: 'Check the entered values and try again.',
          401:
            path === 'account/login'
              ? 'Check your role, username and password. If you still cannot sign in, contact your administrator.'
              : path === 'account/password'
                ? 'Check your current password. If your session expired, sign in again.'
                : 'Your account changed. Reload the page to sign in again.',
          403: 'This action is unavailable.',
          404: 'This record is no longer available. Reload to update the list.',
          409:
            path === 'account/create'
              ? 'That username is already in use.'
              : 'The record has changed. Refresh and retry.',
          429: 'Too many attempts. Wait five minutes and try again.',
          413: 'The upload is too large.',
        } as Record<number, string>
      )[response.status] || 'The server could not complete this action. Please retry.',
    )
  }
  return path === 'pdf' ? (response.blob() as Promise<T>) : response.json()
}
export function download(file: Blob, name: string) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(file)
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 30000)
}
export function csv(text: string, name: string) {
  download(new Blob([text], { type: 'text/csv;charset=utf-8' }), name + '.csv')
}
export function Pdf({ row, id, small = false }: { row: Row; id?: string; small?: boolean }) {
  const { model, notify } = useApp()
  const [busy, set] = useState(false)
  async function run() {
    set(true)
    try {
      download(
        await api<Blob>('pdf', { values: row.values, model, key: id }),
        `Fetal-Health-Risk-Assessment-${id || 'preview'}-${model}.pdf`,
      )
      notify('PDF report downloaded')
    } catch (e) {
      notify(errorText(e))
    } finally {
      set(false)
    }
  }
  return (
    <button
      id={small ? undefined : 'pdf'}
      className={small ? 'iconBtn' : 'btn ' + (id ? 'primary' : '')}
      aria-label={'Download PDF ' + (id || '')}
      title="Download PDF"
      onClick={run}
      disabled={busy}
    >
      {busy ? <Spinner /> : <Download />}
      {!small && (busy ? 'Preparing…' : 'Download PDF')}
    </button>
  )
}
export function Spinner() {
  return <LoaderCircle className="spin" aria-label="Loading" />
}
export function Loading({ text = 'Loading workspace' }: { text?: string }) {
  return (
    <div role="status" className="loading">
      <Spinner />
      {text}…
    </div>
  )
}
export function ErrorLine({ error }: { error: string }) {
  return error ? (
    <p role="alert" className="error">
      <AlertCircle />
      {error}
    </p>
  ) : null
}
export function Badge({ i }: { i: number }) {
  return (
    <span className={'badge c' + i}>
      <i />
      {labels[i]}
    </span>
  )
}
export function Progress({ value }: { value: number }) {
  return (
    <span className="progress">
      <i style={{ width: pct(Math.max(0, Math.min(1, value))) }} />
    </span>
  )
}
export function Select({
  children,
  label,
  value,
  change,
  icon,
}: {
  children: ReactNode
  label: string
  value: string | number
  change: (s: string) => void
  icon?: ReactNode
}) {
  return (
    <label className={'select' + (icon ? ' withIcon' : '')}>
      {icon}
      <select aria-label={label} value={value} onChange={(e) => change(e.target.value)}>
        {children}
      </select>
      <ChevronDown />
    </label>
  )
}
export function Title({ title, sub, children }: { title: string; sub: ReactNode; children?: ReactNode }) {
  useEffect(() => {
    document.title = siteName + ' · ' + title
    return () => {
      document.title = siteName
    }
  }, [title])
  return (
    <div className="heading">
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
      {children && <div className="tools">{children}</div>}
    </div>
  )
}
export const NewButton = ({ patient }: { patient?: string }) => (
  <a className="btn primary" href={patient ? '#new/' + patient : '#new'}>
    <Plus />
    New assessment
  </a>
)
export const Back = ({ to = 'cases', children = 'Assessments' }: { to?: string; children?: ReactNode }) => (
  <a className="back" href={'#' + to}>
    <ArrowLeft />
    {children}
  </a>
)
export function Empty({ title, text, children }: { title: string; text: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <FilePlus2 />
      <h2>{title}</h2>
      <p>{text}</p>
      {children}
    </div>
  )
}
export function Dialog({
  title,
  close,
  children,
  wide = false,
}: {
  title: string
  close: () => void
  children: ReactNode
  wide?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = ref.current!
    el.showModal()
    el.querySelector<HTMLElement>('[data-focus]')?.focus()
    return () => el.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-label={title}
      className={wide ? 'wide' : ''}
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <div className="inside">
        <div className="line">
          <h2>{title}</h2>
          <button className="iconBtn" type="button" onClick={close} aria-label="Close dialog">
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}
export function Confirm({
  title,
  text,
  action,
  close,
  danger = true,
  label = 'Delete',
}: {
  title: string
  text: string
  action: () => Promise<void>
  close: () => void
  danger?: boolean
  label?: string
}) {
  const [busy, set] = useState(false),
    [err, error] = useState('')
  async function run() {
    set(true)
    try {
      await action()
      close()
    } catch (e) {
      error(errorText(e))
      set(false)
    }
  }
  return (
    <Dialog title={title} close={() => !busy && close()}>
      <p>{text}</p>
      <ErrorLine error={err} />
      <div className="actions">
        <button data-focus disabled={busy} className="btn" onClick={close}>
          Cancel
        </button>
        <button disabled={busy} className={danger ? 'btn danger' : 'btn primary'} onClick={run}>
          {busy && <Spinner />}
          {label}
        </button>
      </div>
    </Dialog>
  )
}
