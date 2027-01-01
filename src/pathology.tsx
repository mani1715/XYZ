import { ArrowRight, Flag, TriangleAlert } from 'lucide-react'
import { useMemo } from 'react'
import { labels, models, pct, useApp, type Result, type Row } from './common'
import './pathology.css'

export const referenceFilters = [
  'wrong',
  'path-reference',
  'path-missed',
  'path-false',
  'path-extra',
  'path-hit',
  'class-hit',
  'class-missed',
  'class-false',
]

export function pathMatch(r: Row, filter: string) {
  switch (filter) {
    case 'path-review':
      return r.pathologyReview
    case 'path-reference':
      return r.label === 2
    case 'class-hit':
      return r.label === 2 && r.prediction === 2
    case 'class-missed':
      return r.label === 2 && r.prediction !== 2
    case 'class-false':
      return r.label !== undefined && r.label !== 2 && r.prediction === 2
    case 'path-hit':
      return r.label === 2 && r.pathologyReview
    case 'path-missed':
      return r.label === 2 && !r.pathologyReview
    case 'path-false':
      return r.label !== undefined && r.label !== 2 && r.pathologyReview
    case 'path-extra':
      return r.label === 2 && r.prediction !== 2 && r.pathologyReview
    default:
      return false
  }
}

export function ReviewMark({ row }: { row: Row }) {
  if (row.label === 2 && !row.pathologyReview)
    return <small className="path-mark missed">Missed by both checks</small>
  if (pathMatch(row, 'path-extra')) return <small className="path-mark">Review only</small>
  if (pathMatch(row, 'path-false')) return <small className="path-mark missed">False flag</small>
  if (!row.pathologyReview) return null
  return <small className="path-mark">Pathological review</small>
}

export function ReviewSignal({ r, truth }: { r: Result; truth?: number }) {
  if (!r.pathologyReview && truth !== 2) return null
  const missed = !r.pathologyReview
  const positive = r.prediction === 2
  const crossed = r.pathologyScore >= r.pathologyCutoff
  return (
    <section className="box signal" aria-label="Pathological review">
      {missed ? <TriangleAlert /> : <Flag />}
      <div>
        <h2>
          {missed
            ? 'Missed Pathological case'
            : positive
              ? 'Pathological prediction · Review flagged'
              : 'Additional Pathological review flag'}
        </h2>
        <p>
          {!positive && (
            <>
              The main model predicted <b>{labels[r.prediction]}</b>.{' '}
            </>
          )}
          The separate {r.pathologyModel.toLowerCase()} score is <b>{(100 * r.pathologyScore).toFixed(2)}</b>{' '}
          / 100, {crossed ? 'at or above' : 'below'} the review cutoff of{' '}
          {(100 * r.pathologyCutoff).toFixed(2)}. This score is not a clinical probability.
        </p>
        {truth !== undefined && (
          <p className="signal-reference">
            Dataset label · {labels[truth]} ·{' '}
            {missed
              ? 'Both checks missed this label.'
              : truth !== 2
                ? 'False flag against the dataset label.'
                : positive
                  ? 'The predicted class matches.'
                  : 'Only the additional check caught this case.'}
          </p>
        )}
      </div>
    </section>
  )
}

function useDetection() {
  const { data } = useApp()
  return useMemo(() => {
    const rows = Object.values(data.rows).filter((r) => r.label !== undefined)
    const count = (filter: string) => rows.filter((r) => pathMatch(r, filter)).length
    const positives = count('path-reference')
    return {
      positives,
      negatives: rows.length - positives,
      hits: count('path-hit'),
      missed: count('path-missed'),
      extra: count('path-extra'),
      falseFlags: count('path-false'),
      classifierHits: count('class-hit'),
      falsePredictions: count('class-false'),
      classifierMisses: count('class-missed'),
    }
  }, [data.rows])
}

export function AssessmentDetection({ filter, select }: { filter: string; select: (key: string) => void }) {
  const { model } = useApp()
  const {
    positives,
    negatives,
    hits,
    missed,
    extra,
    falseFlags,
    classifierHits,
    falsePredictions,
    classifierMisses,
  } = useDetection()
  const percent = (num: number, total: number) => (total ? ((100 * num) / total).toFixed(2) + '%' : '—')
  function group(key: string, name: string, n: number, value: string) {
    return (
      <button
        type="button"
        aria-label={name + ' · ' + value}
        aria-pressed={filter === key}
        disabled={!n}
        onClick={() => select(filter === key ? '' : key)}
      >
        {value}
      </button>
    )
  }
  return (
    <section className="box detection" aria-label="Pathological detection">
      <div className="detection-head">
        <div>
          <h2>Pathological detection</h2>
          <small>CTG.xls · All {positives + negatives} evaluation records</small>
        </div>
        <div className="detection-links">
          {group('path-reference', 'Dataset label', positives, `All Pathological (${positives})`)}
          {group('path-extra', 'Review only', extra, `Additional catches (${extra})`)}
        </div>
      </div>
      <table aria-label="Pathological classification and review results">
        <thead>
          <tr>
            <th scope="col">Method</th>
            <th scope="col">Detected</th>
            <th scope="col">Recall</th>
            <th scope="col">Missed</th>
            <th scope="col">False alarms</th>
            <th scope="col">Precision</th>
          </tr>
        </thead>
        <tbody>
          {(
            [
              ['class', models[model], classifierHits, classifierMisses, falsePredictions],
              ['path', 'Combined review', hits, missed, falseFlags],
            ] as const
          ).map(([id, name, tp, fn, fp]) => (
            <tr key={id}>
              <th scope="row">{name}</th>
              <td>{group(id + '-hit', name + ' detected', tp, tp + ' / ' + positives)}</td>
              <td>
                <strong>{percent(tp, positives)}</strong>
              </td>
              <td>{group(id + '-missed', name + ' missed', fn, String(fn))}</td>
              <td>{group(id + '-false', name + ' false alarms', fp, String(fp))}</td>
              <td>{percent(tp, tp + fp)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

export function PathologyResults({ open }: { open: (filter: string) => void }) {
  const { data, model, setMine } = useApp()
  const { positives, negatives, hits, missed, extra, falseFlags, classifierHits, falsePredictions } =
    useDetection()
  const ratio = (a: number, b: number) => (b ? pct(a / b) : '—')
  return (
    <section className="box pad section path-results">
      <h2>Pathological detection</h2>
      <p className="subtitle">
        {positives} Pathological records and {negatives} other records. The review flag includes every
        Pathological prediction and any {data.pathology.model.toLowerCase()} score at or above{' '}
        {(data.pathology.cutoff * 100).toFixed(2)} / 100. It leaves the predicted class unchanged.
      </p>
      <div className="path-comparison">
        {(
          [
            [models[model] + ' prediction', classifierHits, falsePredictions],
            ['Combined review flag', hits, falseFlags],
          ] as const
        ).map(([name, tp, fp]) => (
          <div key={name}>
            <h3>{name}</h3>
            <strong>{ratio(tp, positives)} recall</strong>
            <p>
              {tp} of {positives} caught · {positives - tp} missed
            </p>
            <p>
              {fp} false {fp === 1 ? 'positive' : 'positives'} · {ratio(tp, tp + fp)} precision
            </p>
          </div>
        ))}
      </div>
      <div className="path-actions">
        {(
          [
            ['path-reference', 'All Pathological', positives],
            ['path-extra', 'Additional catches', extra],
            ['path-missed', 'Missed by both', missed],
            ['path-false', 'False flags', falseFlags],
          ] as const
        ).map(([key, text, n]) => (
          <button
            key={key}
            className="link"
            disabled={!n}
            onClick={() => {
              setMine(false)
              open(key)
            }}
          >
            {text} ({n}) <ArrowRight />
          </button>
        ))}
      </div>
      <p className="subtitle">
        These are internal results on held-out CTG segments. Several segments can come from one recording. A
        missing flag cannot rule out a concern.
      </p>
    </section>
  )
}
