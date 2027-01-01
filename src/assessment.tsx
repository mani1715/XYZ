import { cuts } from '../rules.json'
import { useEffect, useState, useRef, type FormEvent } from 'react'
import {
  ArrowRight,
  ArrowLeft,
  CloudUpload,
  FileDown,
  RefreshCcw,
  Check,
  UserPlus,
  Save,
  Trash2,
  Pencil,
  Info,
  TriangleAlert,
  FlaskConical,
  Layers,
} from 'lucide-react'
import Papa from 'papaparse'
import {
  api,
  Back,
  Badge,
  Confirm,
  csv,
  Dialog,
  Empty,
  ErrorLine,
  errorText,
  go,
  Loading,
  models,
  labels,
  Pdf,
  Progress,
  pct,
  read,
  store,
  Select,
  Spinner,
  Title,
  useApp,
  type Result,
} from './common'
import { groups, check, limits, descriptions } from './features'
import { PatientForm } from './patients'
import { CompareModels, ReviewControl } from './reviewDesk'
import { IndexShap } from './indexShap'
import { ReviewSignal } from './pathology'
import './details.css'
type Draft = { owner: string | null; route: string; values: string[]; patient: string; step: number }
type Preview = { values: number[]; route: string; key?: string; patient: string; owner: string | null }
function parse<T>(key: string): T | null {
  try {
    return JSON.parse(read(key) || 'null')
  } catch {
    return null
  }
}
function sourceBack(id?: string, patient?: string) {
  if (id) return <Back to={id}>{id}</Back>
  if (patient) return <Back to={patient}>{patient}</Back>
  return <Back />
}
function CsvUpload({ close, fill }: { close: () => void; fill: (v: string[]) => void }) {
  const { data } = useApp()
  const [err, fail] = useState(''),
    [drag, set] = useState(false)
  const file = useRef<HTMLInputElement>(null)
  async function importFile(f?: File) {
    if (!f) return
    fail('')
    try {
      if (f.size > 32000 || !f.name.toLowerCase().endsWith('.csv'))
        throw Error('Choose a CSV file under 32 KB.')
      const parsed = Papa.parse<string[]>(await f.text(), { skipEmptyLines: 'greedy', delimiter: ',' })
      if (parsed.errors.length || parsed.data.length !== 2)
        throw Error('Use a header and exactly one assessment row.')
      const [headers, values] = parsed.data
      const order = data.keys.map((k) => headers.findIndex((h) => h.trim().toLowerCase() === k.toLowerCase()))
      if (order.includes(-1) || values.length !== 21 || headers.length !== 21)
        throw Error(
          'Use all 21 feature codes exactly once, with no extra columns. Download the template below.',
        )
      const row = order.map((i) => values[i].trim())
      const invalid = row
        .map((_, i) => (check(i, row) ? data.keys[i] + ' · ' + check(i, row) : ''))
        .filter(Boolean)
      if (invalid.length) throw Error(invalid.slice(0, 4).join(' / '))
      fill(row)
      close()
    } catch (e) {
      fail(errorText(e))
    }
  }
  return (
    <Dialog title="Import CTG values" close={close}>
      <p>
        Use one simulated record with the 21 feature codes as column names. Importing replaces your current
        inputs.
      </p>
      <input
        type="file"
        hidden
        ref={file}
        accept=".csv"
        onChange={(e) => {
          importFile(e.target.files?.[0])
          e.target.value = ''
        }}
      />
      <button
        className={'drop ' + (drag ? 'over' : '')}
        onDragOver={(e) => {
          e.preventDefault()
          set(true)
        }}
        onDragLeave={() => set(false)}
        onDrop={(e) => {
          e.preventDefault()
          set(false)
          importFile(e.dataTransfer.files[0])
        }}
        onClick={() => file.current?.click()}
      >
        <CloudUpload />
        <b>Choose a CSV or drop it here</b>
        <small>Maximum 32 KB</small>
      </button>
      <ErrorLine error={err} />
      <button
        className="link"
        onClick={() =>
          csv(
            data.keys.join(',') + '\r\n' + Object.values(data.rows)[0].values.join(','),
            'Fetal-Health-Risk-Assessment-example',
          )
        }
      >
        <FileDown />
        Download CSV template with sample values
      </button>
    </Dialog>
  )
}
let cached: { values: number[]; model: string; result: Result } | null = null
export function Editor({ from, patient }: { from?: string; patient?: string }) {
  const { data, model, path, notify } = useApp()
  const row = from ? data.rows[from] : null
  const blank = () => Array<string>(21).fill('')
  const old = parse<Draft>('draft')
  const restored = old && old.route === path && (old.owner === data.user || !old.owner) ? old : null
  const [v, set] = useState<string[]>(() => restored?.values || row?.values.map(String) || blank())
  const [step, move] = useState(restored?.step || 0)
  const [profile, link] = useState(restored?.patient || patient || row?.patient || '')
  const [modal, open] = useState(''),
    [error, fail] = useState(''),
    [busy, lock] = useState(false)
  const [touched, touch] = useState<number[]>([]),
    [started, start] = useState(Boolean(restored))
  const { name, start: first, end, hint } = groups[step]
  const issues = v.map((_, i) => check(i, v)),
    count = issues.filter((e) => !e).length
  const updating = from?.startsWith('MY-')
  const active = useRef(true)
  useEffect(
    () => () => {
      active.current = false
    },
    [],
  )
  useEffect(() => {
    if (started)
      store('draft', JSON.stringify({ route: path, owner: data.user, values: v, step, patient: profile }))
  }, [v, step, profile, started, data.user])
  function fill(row: string[]) {
    set(row)
    touch([])
    move(0)
    fail('')
    start(true)
    notify('21 values loaded. Review the inputs before running.')
  }
  function sample() {
    fill(
      Object.values(data.rows)
        .find((r) => r.label === 1)!
        .values.map(String),
    )
  }
  function update(i: number, s: string) {
    const row = v.slice()
    row[i] = s
    if ((i === 12 || i === 13) && row[12] && row[13]) row[11] = String(+row[13] - +row[12])
    set(row)
    fail('')
    start(true)
  }
  function nav(i: number) {
    move(i)
    fail('')
    window.scrollTo(0, 0)
  }
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (busy) return
    if (count !== 21) {
      const invalid = issues.findIndex((err, i) => i >= first && i < end && err)
      if (invalid < 0 && step < 2) {
        nav(step + 1)
        return
      }
      const target = invalid >= 0 ? invalid : issues.findIndex(Boolean)
      const section = groups.findIndex((g) => g.start <= target && g.end > target)
      touch(v.map((_, i) => i).filter((i) => i < groups[section].end && i >= groups[section].start))
      move(section)
      fail('Check the highlighted fields to continue.')
      requestAnimationFrame(() => document.getElementById('f' + target)?.focus())
      return
    }
    if (profile && !Object.hasOwn(data.patients, profile)) {
      fail('Select another patient or choose Unassigned.')
      return
    }
    const values = v.map(Number)
    lock(true)
    fail('')
    try {
      const result = await api<Result>('predict', { values, model })
      if (!active.current) return
      cached = { values, model, result }
      store(
        'preview',
        JSON.stringify({
          values,
          route: path,
          key: updating ? from : undefined,
          owner: data.user,
          patient: profile,
        }),
      )
      go('result')
    } catch (e) {
      fail(errorText(e))
    } finally {
      lock(false)
    }
  }
  return (
    <>
      {sourceBack(from, patient)}
      <Title
        title={updating ? 'Edit ' + from : 'New assessment'}
        sub="Use simulated CTG measurements only. Do not enter patient identifiers."
      >
        <button
          id="sample"
          className="btn"
          disabled={busy}
          onClick={() => (started && v.some(Boolean) ? open('sample') : sample())}
        >
          <FlaskConical />
          Load example
        </button>
        <button className="btn" disabled={busy} onClick={() => open('upload')}>
          <CloudUpload />
          Import CSV
        </button>
      </Title>
      <div className="entry">
        <form className="box" onSubmit={submit} noValidate>
          <fieldset disabled={busy}>
            <div className="steps">
              {groups.map((g, i) => (
                <button
                  type="button"
                  key={i}
                  onClick={() => nav(i)}
                  aria-current={step === i ? 'step' : undefined}
                >
                  <span>{!issues.slice(g.start, g.end).some(Boolean) ? <Check /> : i + 1}</span>
                  {g.short}
                </button>
              ))}
            </div>
            <div className="pad">
              <h2>{name}</h2>
              <p className="subtitle">{hint}</p>
              <div className="fields">
                {v.map((val, i) => {
                  if (i < first || i >= end) return null
                  const { unit, min, max, decimal } = limits(i)
                  const issue = touched.includes(i) ? issues[i] : ''
                  return (
                    <div key={i} className="field">
                      <label htmlFor={'f' + i}>
                        {data.names[i].replace(/ \(.+\)| \/ s/g, '')} <span>{data.keys[i]}</span>
                      </label>
                      <div className="inputUnit">
                        <input
                          autoComplete="off"
                          id={'f' + i}
                          aria-invalid={!!issue}
                          aria-describedby={'hint' + i}
                          type="number"
                          min={min}
                          max={max}
                          step={decimal ? 'any' : 1}
                          inputMode={i === 20 ? 'text' : decimal ? 'decimal' : 'numeric'}
                          required
                          placeholder={i === 11 ? 'Auto from min & max' : decimal ? '0.00' : '—'}
                          value={val}
                          onChange={(e) => update(i, e.target.value)}
                          onBlur={() => touch((t) => [...new Set([...t, i])])}
                        />
                        <span>{unit}</span>
                      </div>
                      <small className={issue ? 'bad' : ''} id={'hint' + i}>
                        {issue || descriptions[i]}
                      </small>
                    </div>
                  )
                })}
              </div>
              <ErrorLine error={error} />
            </div>
            <div className="line formBottom pad">
              <button type="button" className="link" onClick={() => open('clear')}>
                <RefreshCcw />
                Reset
              </button>
              <div className="tools">
                {step > 0 && (
                  <button className="btn" type="button" onClick={() => nav(step - 1)}>
                    <ArrowLeft />
                    Back
                  </button>
                )}
                <button className="btn primary" type="submit">
                  {busy ? (
                    <>
                      <Spinner />
                      Running…
                    </>
                  ) : (
                    <>
                      {count === 21 || step === 2 ? 'Run assessment' : 'Continue'}
                      <ArrowRight />
                    </>
                  )}
                </button>
              </div>
            </div>
          </fieldset>
        </form>
        <div className="box pad entryAside">
          <h2>Assessment setup</h2>
          <div className="line">
            <span>
              <Layers />
              {models[model]}
            </span>
            <small>Active model</small>
          </div>
          <div className="line">
            <b>CTG inputs</b>
            <small>{count} of 21 ready</small>
          </div>
          <Progress value={count / 21} />
          {started && <p>Draft saved in this tab.</p>}
          <hr />
          <h3>Simulated patient</h3>
          <Select
            label="Link patient"
            value={profile}
            change={(s) => {
              link(s)
              start(true)
            }}
          >
            <option value="">Unassigned</option>
            {Object.keys(data.patients).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </Select>
          <button className="link" type="button" onClick={() => open('profile')}>
            <UserPlus />
            Add patient
          </button>
        </div>
      </div>
      {modal === 'upload' && <CsvUpload close={() => open('')} fill={fill} />}
      {modal === 'sample' && (
        <Confirm
          title="Load an example?"
          text="This replaces the current inputs with one record from CTG.xls."
          close={() => open('')}
          label="Load example"
          danger={false}
          action={async () => sample()}
        />
      )}
      {modal === 'clear' && (
        <Confirm
          title="Reset all 21 inputs?"
          text="This clears the draft values. Saved records are unchanged."
          close={() => open('')}
          label="Reset"
          action={async () => {
            set(blank())
            move(0)
            touch([])
            fail('')
            start(false)
            store('draft')
            store('preview')
          }}
        />
      )}
      {modal === 'profile' && (
        <PatientForm
          close={() => open('')}
          done={(key) => {
            link(key)
            start(true)
          }}
        />
      )}
    </>
  )
}

export function Bars({ items }: { items: [string, number][] }) {
  const largest = Math.max(...items.map((a) => Math.abs(a[1]))) || 1
  return (
    <div className="bars">
      {items.map(([name, v]) => (
        <div key={name} className={v < 0 ? 'negative' : ''}>
          <span>{name}</span>
          <Progress value={Math.abs(v) / largest} />
          <b>
            {v > 0 ? '+' : ''}
            {v.toFixed(3)}
          </b>
        </div>
      ))}
    </div>
  )
}
export function Tabs({ names, tab, change }: { names: string[]; tab: number; change: (v: number) => void }) {
  return (
    <div className="tabs">
      {names.map((name, i) => (
        <button type="button" key={i} aria-pressed={tab === i} onClick={() => change(i)}>
          {name}
        </button>
      ))}
    </div>
  )
}
function Explanation({ r }: { r: Result }) {
  const { data } = useApp()
  const effects = r.effects
    .map((v, i): [string, number] => [data.names[i], v])
    .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
  const vals = [r.base, ...r.steps.map((s) => s.end)],
    low = Math.min(...vals),
    range = Math.max(...vals) - low || 1
  return (
    <>
      <IndexShap r={r} />
      <div className="pair">
        <section className="box pad">
          <h2>Why the model predicted {labels[r.prediction]}</h2>
          <p className="subtitle">
            These are the six largest SHAP effects on the raw {labels[r.prediction]} score. Positive values
            support this class. Negative values work against it.
          </p>
          <Bars items={effects.slice(0, 6)} />
          <p className="subtitle">
            All three class scores determine the probabilities. Raw class scores and index points use
            different units.
          </p>
        </section>
        <section className="box pad">
          <h2>SHAP waterfall</h2>
          <p className="subtitle">
            The base margin of {r.base.toFixed(3)} shifts to {vals.at(-1)!.toFixed(3)} for the predicted
            class. Positive values increase this margin.
          </p>
          <div className="bars">
            {r.steps.map(({ name, start, end }) => (
              <div key={name} className={end < start ? 'negative' : ''}>
                <span>{name}</span>
                <span className="progress">
                  <i
                    style={{
                      marginLeft: pct((Math.min(start, end) - low) / range),
                      width: pct(Math.abs(end - start) / range),
                    }}
                  />
                </span>
                <b>
                  {end > start ? '+' : ''}
                  {(end - start).toFixed(3)}
                </b>
              </div>
            ))}
          </div>
        </section>
      </div>
      {r.lime ? (
        <div className="pair section">
          <section className="box pad">
            <h2>LIME approximation</h2>
            <p className="subtitle">
              Local probability weights · Weighted R² {r.fidelity.toFixed(3)}. Low values indicate poor local
              agreement.
            </p>
            <Bars items={r.lime.slice(0, 8).map((l) => [data.names[l.index], l.weight])} />
          </section>
          <section className="box">
            <div className="pad">
              <h2>Observed counterfactual</h2>
              <p className="subtitle">
                The nearest development example with a different prediction is {labels[r.contrastClass]}. This
                comparison does not imply causality or suggest treatment.
              </p>
            </div>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th>Feature</th>
                    <th>Input</th>
                    <th>Example</th>
                  </tr>
                </thead>
                <tbody>
                  {r.values.map(
                    (v, i) =>
                      v !== r.contrast[i] && (
                        <tr key={i}>
                          <td>{data.keys[i]}</td>
                          <td>{v}</td>
                          <td>{r.contrast[i]}</td>
                        </tr>
                      ),
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      ) : (
        <p className="note">
          <Info />
          Select Stack v2 at the top of the page for LIME and an observed counterfactual on the same inputs.
        </p>
      )}
    </>
  )
}
function Summary({ r, show }: { r: Result; show: () => void }) {
  return (
    <>
      <div className="pair">
        <section className="box pad">
          <div className="line">
            <h2>Predicted class</h2>
            <Badge i={r.prediction} />
          </div>
          <div className="probabilities">
            {labels.map((l, i) => (
              <div key={i} className={'c' + i}>
                <span>{l}</span>
                <Progress value={r.probabilities[i]} />
                <b>{pct(r.probabilities[i])}</b>
              </div>
            ))}
          </div>
          <div className="index">
            <small>Experimental index</small>
            <div>
              <strong>{r.score.toFixed(1)}</strong> / 100 <b>{r.band}</b>
            </div>
            <p>50 × P(Suspect) + 100 × P(Pathological)</p>
            <div className="index-bands">
              {['Low', 'Intermediate', 'High'].map((band, i) => (
                <span key={band} className={band === r.band ? 'selected' : ''}>
                  {band} <b>{['< ' + cuts[0], cuts[0] + ' to < ' + cuts[1], '≥ ' + cuts[1]][i]}</b>
                </span>
              ))}
            </div>
            <p>
              Bands use the unrounded index. These are research cutoffs with no validated clinical meaning.
            </p>
          </div>
        </section>
        <IndexShap r={r} show={show} />
      </div>
      <div className="review section">
        {r.uncertain || r.pathologyReview ? <TriangleAlert /> : <Info />}
        <div>
          <h3>{r.pathologyReview ? (r.uncertain ? 'Pathological review · Low confidence' : 'Pathological review flagged')
            : r.uncertain ? 'Low confidence · Manual review flagged' : 'Independent review required'}</h3>
          <p>{r.recommendation}</p>
          <p>
            Confidence is the largest model probability. It does not establish a diagnosis or measure clinical
            risk.
          </p>
          <small>
            {r.modelVersion} · Review rules {r.ruleVersion}
          </small>
        </div>
      </div>
    </>
  )
}
export function Detail({ fromDesk }: { fromDesk?: string }) {
  const { data, model, path, notify, refresh, setMine } = useApp()
  const id = fromDesk ?? (path === 'result' ? undefined : path)
  const row = id ? data.rows[id] : undefined
  const preview = !id ? parse<Preview>('preview') : null
  const own = id?.startsWith('MY-')
  const profile = row?.patient || preview?.patient
  const values = row?.values || preview?.values
  const [tab, select] = useState(fromDesk?.startsWith('CTG-') ? 3 : 0),
    [error, fail] = useState(''),
    [retry, again] = useState(0)
  const explanation = useRef<HTMLDivElement>(null)
  const [saving, lock] = useState(false),
    [remove, confirm] = useState(false)
  const [res, result] = useState<{ model: string; r: Result } | null>(null)
  const signature = JSON.stringify(values)
  const r = res?.model === model && JSON.stringify(res.r.values) === signature ? res.r : null
  useEffect(() => {
    if (!values || (preview?.owner && preview.owner !== data.user)) return
    fail('')
    if (cached?.model === model && JSON.stringify(values) === JSON.stringify(cached.values)) {
      result({ r: cached.result, model })
      return
    }
    const cancel = new AbortController()
    api<Result>(
      'predict',
      { model, values },
      undefined,
      AbortSignal.any([cancel.signal, AbortSignal.timeout(45000)]),
    )
      .then((r) => {
        if (!cancel.signal.aborted) result({ r, model })
      })
      .catch((e) => {
        if (!cancel.signal.aborted) fail(errorText(e))
      })
    return () => cancel.abort()
  }, [model, path, retry, signature])
  async function save() {
    lock(true)
    try {
      const { key } = await api<{ key: string }>(
        'save',
        { key: preview?.key, model, values, patient: profile || null },
        data.user,
      )
      store('draft')
      store('preview')
      store('filter')
      store('q')
      store('page')
      cached = null
      setMine(true)
      await refresh()
      go(key, true)
      notify('Assessment saved as ' + key)
    } catch (e) {
      notify(errorText(e))
      lock(false)
    }
  }
  if (!values || (preview?.owner && preview.owner !== data.user))
    return (
      <Empty title="Preview unavailable" text="This tab no longer has the preview.">
        <a href="#new" className="btn">
          New assessment
        </a>
      </Empty>
    )
  const back = fromDesk ? (
    <Back to="reviews">Review desk</Back>
  ) : preview ? (
    <Back to={preview.route}>Back to inputs</Back>
  ) : (
    <Back />
  )
  if (error)
    return (
      <>
        {back}
        <Empty title="Could not run assessment" text={error}>
          <button className="btn" onClick={() => again(retry + 1)}>
            Retry
          </button>
        </Empty>
      </>
    )
  if (!r)
    return (
      <>
        {back}
        <Loading text="Computing prediction and explanations" />
      </>
    )
  return (
    <>
      {back}
      <Title
        title={id || 'Assessment preview'}
        sub={
          <>
            {models[model]} ·{' '}
            {row?.label != null
              ? 'Dataset label · ' + labels[row.label]
              : preview
                ? 'Not saved yet'
                : 'Saved inputs'}{' '}
            {profile && (
              <>
                {' '}
                · <a href={'#' + profile}>{profile}</a>
              </>
            )}
          </>
        }
      >
        {own && (
          <button className="btn" aria-label="Delete assessment" onClick={() => confirm(true)}>
            <Trash2 />
          </button>
        )}
        {id && (
          <a className="btn" href={'#edit/' + id}>
            <Pencil />
            {own ? 'Edit' : 'Use as template'}
          </a>
        )}
        <Pdf row={r} id={id} />
        {!id && (
          <button className="btn primary" disabled={saving} onClick={save}>
            {saving ? <Spinner /> : <Save />}
            {preview?.key ? 'Save changes' : 'Save assessment'}
          </button>
        )}
      </Title>
      <ReviewSignal r={r} truth={row?.label} />
      {own && row && row.revision !== undefined && <ReviewControl id={id!} row={row} result={r} />}
      <Tabs names={['Overview', 'Explanation', 'CTG inputs', 'Compare models']} tab={tab} change={select} />
      {tab === 0 ? (
        <Summary
          r={r}
          show={() => {
            select(1)
            requestAnimationFrame(() => {
              explanation.current?.focus({ preventScroll: true })
              explanation.current?.scrollIntoView({ block: 'start' })
            })
          }}
        />
      ) : tab === 3 ? (
        <CompareModels current={r} reference={row?.label} />
      ) : tab === 1 ? (
        <div
          ref={explanation}
          className="explanation-region"
          tabIndex={-1}
          aria-label="Model explanations"
          role="region"
        >
          <Explanation r={r} />
        </div>
      ) : (
        <div className="box scroll">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Feature</th>
                <th>Value</th>
                <th>SHAP · {labels[r.prediction]} score</th>
              </tr>
            </thead>
            <tbody>
              {r.values.map((v, i) => (
                <tr key={i}>
                  <td>{data.keys[i]}</td>
                  <td>{data.names[i]}</td>
                  <td>{v}</td>
                  <td>{r.effects[i].toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {remove && (
        <Confirm
          title={'Delete ' + id + '?'}
          text="The saved assessment will be permanently removed from this account."
          close={() => confirm(false)}
          action={async () => {
            await api('save', { key: id, delete: true }, data.user)
            await refresh()
            setMine(true)
            go('cases', true)
            notify('Assessment deleted')
          }}
        />
      )}
    </>
  )
}
