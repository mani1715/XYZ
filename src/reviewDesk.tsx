import { useEffect, useState } from 'react'
import {
  ArrowRight,
  ArrowLeftRight,
  CheckCheck,
  FolderCheck,
  ClipboardList,
  Undo2,
  Download,
} from 'lucide-react'
import {
  api,
  useApp,
  Title,
  pct,
  models,
  labels,
  csv,
  Loading,
  ErrorLine,
  errorText,
  Badge,
  Progress,
  Empty,
  NewButton,
  formatDate,
  type Row,
  type Result,
  type Model,
} from './common'
import './reviewDesk.css'

// Public examples selected by evidence.packets(). No patient identifiers.
const examples = [
  'CTG-0598',
  'CTG-0698',
  'CTG-1728',
  'CTG-0596',
  'CTG-1337',
  'CTG-1603',
  'CTG-0013',
  'CTG-0021',
  'CTG-0056',
]

export function ReviewDesk() {
  const { data, model } = useApp()
  const [filter, choose] = useState('pending')
  const [limit, more] = useState(12)
  const saved = Object.entries(data.rows).filter(([key]) => key.startsWith('MY-'))
  const pending = saved.filter(([, r]) => !r.reviewed).sort((a, b) => a[1].confidence - b[1].confidence)
  const flagged = pending.filter(([, r]) => r.uncertain)
  const reviewed = saved.filter(([, r]) => r.reviewed)
  const shown = filter === 'flagged' ? flagged : filter === 'reviewed' ? reviewed : pending
  function worksheet() {
    const lines = examples.flatMap((id) => [models.cat, models.stack].map((m) => [id, m, '', '', '', '', '']))
    csv(
      [['case', 'model', 'plausibility', 'concerns', 'revision', 'reviewer_code', 'date'], ...lines]
        .map((row) => row.join(','))
        .join('\r\n'),
      'Fetal-Health-Risk-Assessment-guide-worksheet',
    )
  }
  return (
    <>
      <Title
        title="Review desk"
        sub={`Your saved assessments for ${models[model]}. Low confidence is below ${pct(data.cutoff)}.`}
      >
        <NewButton />
      </Title>
      <div className="review-metrics">
        {(
          [
            ['pending', 'Awaiting review', pending.length],
            ['flagged', 'Low confidence', flagged.length],
            ['reviewed', 'Reviewed', reviewed.length],
          ] as const
        ).map(([k, title, n]) => (
          <button
            key={k}
            className="box"
            aria-pressed={filter === k}
            onClick={() => {
              choose(k)
              more(12)
            }}
          >
            <span>{title}</span>
            <b>{n}</b>
          </button>
        ))}
      </div>
      <section className="box section queue-box">
        <div className="pad">
          <h2>
            {filter === 'flagged'
              ? 'Flagged for manual review'
              : filter === 'reviewed'
                ? 'Reviewed assessments'
                : 'Pending assessments'}
          </h2>
          <p className="subtitle">
            {filter === 'reviewed'
              ? 'Open a case to return it to the queue.'
              : 'Lowest confidence first. Open a record to inspect the inputs and explanation before marking it reviewed.'}
          </p>
        </div>
        {shown.length ? (
          <>
            {shown.slice(0, limit).map(([id, r]) => (
              <a className="desk-row" href={'#reviews/' + id} key={id}>
                <div>
                  <strong>{id}</strong>
                  <small>
                    {r.patient || 'Unassigned'} ·{' '}
                    {r.reviewed ? 'Reviewed ' + formatDate(r.reviewed) : 'Revision ' + r.revision}
                  </small>
                </div>
                <Badge i={r.prediction} />
                <div>
                  <b>{pct(r.confidence)}</b>
                  <small>{r.uncertain ? 'Low confidence' : 'Confidence'}</small>
                </div>
                <div>
                  <b>{r.score.toFixed(1)}</b>
                  <small>Index / 100</small>
                </div>
                <ArrowRight />
              </a>
            ))}
            {shown.length > limit && (
              <button className="link pad" onClick={() => more((n) => n + 12)}>
                Show more
              </button>
            )}
          </>
        ) : (
          <Empty
            title={
              !saved.length
                ? 'No saved assessments'
                : filter === 'flagged'
                  ? 'No pending low-confidence cases'
                  : filter === 'reviewed'
                    ? 'No reviews yet'
                    : 'No pending reviews'
            }
            text={
              !saved.length
                ? 'Save a simulated assessment to add it here. The public examples below stay separate.'
                : 'Review status is specific to the model and saved revision.'
            }
          />
        )}
      </section>
      <section className="box pad section">
        <div className="study-heading">
          <h2>
            <ClipboardList /> Guide review cases
          </h2>
          <button className="btn" onClick={worksheet}>
            <Download /> Review worksheet
          </button>
        </div>
        <p className="subtitle">
          These nine public examples include errors and low-confidence predictions. Compare both models and
          record feedback in the worksheet. They are a selected sample and cannot estimate overall accuracy.
        </p>
        <div className="case-links">
          {examples.map((id) => (
            <a href={'#reviews/' + id} key={id}>
              {id} <ArrowLeftRight />
            </a>
          ))}
        </div>
      </section>
    </>
  )
}

export function ReviewControl({ id, row, result }: { id: string; row: Row; result: Result }) {
  const { data, model, refresh, notify } = useApp()
  const [busy, lock] = useState(false)
  const [error, fail] = useState('')
  const done = !!row.reviewed
  async function save() {
    lock(true)
    fail('')
    try {
      await api(
        'review',
        {
          key: id,
          revision: row.revision,
          reviewed: !done,
          model,
          modelVersion: result.modelVersion,
          ruleVersion: result.ruleVersion,
        },
        data.user,
      )
      await refresh()
      notify(done ? 'Assessment reopened' : 'Review recorded')
    } catch (e) {
      fail(errorText(e))
    } finally {
      lock(false)
    }
  }
  return (
    <section className="review-control box">
      <div>
        <h2>
          {done ? <FolderCheck /> : <ClipboardList />}
          {done
            ? 'Reviewed ' + formatDate(row.reviewed!)
            : row.uncertain
              ? 'Low confidence · Review pending'
              : 'Review pending'}
        </h2>
        <p>
          {models[model]} · Revision {row.revision}. Editing resets the review. This tracks a research check
          only.
        </p>
      </div>
      <button className="btn" type="button" disabled={busy} onClick={save}>
        {done ? <Undo2 /> : <CheckCheck />}
        {done ? 'Reopen review' : 'Mark reviewed'}
      </button>
      {error && <ErrorLine error={error} />}
    </section>
  )
}

function ModelPanel({ r, model }: { r: Result; model: Model }) {
  const { data } = useApp()
  return (
    <section className="box pad compare-panel">
      <div className="study-heading">
        <h2>{models[model]}</h2>
        <Badge i={r.prediction} />
      </div>
      <div className="compare-stats">
        <div>
          <small>Confidence</small>
          <b>{pct(r.confidence)}</b>
        </div>
        <div>
          <small>Index · {r.band}</small>
          <b>{r.score.toFixed(1)} / 100</b>
        </div>
      </div>
      <p className={r.uncertain ? 'manual-flag' : 'review-standard'}>
        {r.uncertain ? 'Low confidence · Manual review flagged' : 'Independent review required'}
      </p>
      <div className="probabilities">
        {labels.map((l, i) => (
          <div key={l} className={'c' + i}>
            <span>{l}</span>
            <Progress value={r.probabilities[i]} />
            <b>{pct(r.probabilities[i])}</b>
          </div>
        ))}
      </div>
      {r.indexShap && (
        <>
          <h3>Largest SHAP effects on the index</h3>
          {r.indexShap.factors.slice(0, 3).map((f) => (
            <div className="compare-effect" key={f.name}>
              <span>
                {f.name}
                <small>
                  {f.indices.map((i) => data.keys[i]).join(' · ')} · {f.value}
                </small>
              </span>
              <b>
                {f.points > 0 ? '+' : ''}
                {f.points.toFixed(1)} pts
              </b>
            </div>
          ))}
        </>
      )}
      <small>{r.modelVersion}</small>
    </section>
  )
}

export function CompareModels({ current, reference }: { current: Result; reference?: number }) {
  const { model } = useApp()
  const [second, set] = useState<Result>()
  const [error, fail] = useState('')
  const [attempt, retry] = useState(0)
  const other = model === 'cat' ? 'stack' : 'cat'
  useEffect(() => {
    const abort = new AbortController()
    set(undefined)
    fail('')
    api<Result>(
      'predict',
      { model: other, values: current.values },
      undefined,
      AbortSignal.any([abort.signal, AbortSignal.timeout(45000)]),
    )
      .then((r) => {
        if (!abort.signal.aborted) set(r)
      })
      .catch((e) => {
        if (!abort.signal.aborted) fail(errorText(e))
      })
    return () => abort.abort()
  }, [current, other, attempt])
  if (error)
    return (
      <>
        <ErrorLine error={error} />
        <button className="btn" onClick={() => retry(attempt + 1)}>
          Retry comparison
        </button>
      </>
    )
  if (!second) return <Loading text="Scoring the same 21 inputs with the other model" />
  const cat = model === 'cat' ? current : second,
    stack = model === 'stack' ? current : second
  const agree = cat.prediction === stack.prediction
  const mismatch = reference !== undefined && [cat, stack].filter((r) => r.prediction !== reference).length
  const gap = Math.abs(cat.score - stack.score)
  return (
    <>
      <div className="box pad comparison-info">
        <h2>
          {agree ? `Both models predict ${labels[cat.prediction]}` : 'The models predict different classes'}
        </h2>
        <p>
          Same 21 inputs · {gap.toFixed(1)} index points apart.{' '}
          {reference !== undefined && (
            <>
              The dataset label is <b>{labels[reference]}</b>.{' '}
              {mismatch === 2
                ? 'Both predictions differ from that label.'
                : mismatch === 1
                  ? 'One prediction differs from that label.'
                  : 'Both match the label.'}
            </>
          )}
        </p>
        <p>
          Agreement cannot establish correctness. Inspect each explanation and the source data independently.
        </p>
      </div>
      <div className="pair section">
        <ModelPanel model="cat" r={cat} />
        <ModelPanel model="stack" r={stack} />
      </div>
      <p className="subtitle">
        Comparison leaves your selected model unchanged. The assessment PDF uses {models[model]}.
      </p>
    </>
  )
}
