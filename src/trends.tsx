import { useEffect, useState } from 'react'
import { Download, RefreshCw } from 'lucide-react'
import { api, csv, Title, Loading, errorText, ErrorLine } from './common'
import './trends.css'

const bands = ['low', 'intermediate', 'high'] as const
type Month = { month: string } & Record<(typeof bands)[number], number>
const total = (m: Month) => m.low + m.intermediate + m.high

export function Trends() {
  const [months, set] = useState<Month[]>([])
  const [error, fail] = useState('')
  const [revision, refresh] = useState(0)
  useEffect(() => {
    const abort = new AbortController()
    set([])
    fail('')
    api<{ months: Month[] }>(
      'admin/trends',
      undefined,
      undefined,
      AbortSignal.any([abort.signal, AbortSignal.timeout(30000)]),
    )
      .then((r) => {
        if (!abort.signal.aborted) set(r.months)
      })
      .catch((e) => {
        if (!abort.signal.aborted) fail(errorText(e))
      })
    return () => abort.abort()
  }, [revision])
  function exportTrends() {
    const rows = [
      ['month_utc', 'low', 'intermediate', 'high', 'total_saves'],
      ...months.map((m) => [m.month, m.low, m.intermediate, m.high, total(m)]),
    ]
    csv(rows.map((row) => row.join(',')).join('\r\n'), 'Fetal-Health-Risk-Assessment-monthly-saves')
  }
  const max = Math.max(1, ...months.map(total))
  const count = months.reduce((s, m) => s + total(m), 0)
  return (
    <>
      <Title
        title="Hospital trends"
        sub="Simulated assessment saves across all accounts · Six months ending this month (UTC)"
      >
        <button className="btn" onClick={() => refresh((i) => i + 1)}>
          <RefreshCw /> Refresh
        </button>
        <button className="btn" onClick={exportTrends} disabled={!months.length}>
          <Download /> Export CSV
        </button>
      </Title>
      {error ? (
        <ErrorLine error={error} />
      ) : !months.length ? (
        <Loading text="Loading trends" />
      ) : (
        <>
          <div className="trend-grid">
            {bands.map((b) => (
              <section key={b} className="box pad">
                <h2>
                  <i className={'mark-' + b} />
                  {b}
                </h2>
                <strong>{months.reduce((s, m) => s + m[b], 0)}</strong>
                <span>of {count} saves</span>
              </section>
            ))}
          </div>
          <section className="section box pad trend-chart">
            <h2>Monthly saves by index band</h2>
            <p className="graphSub">
              {count
                ? 'Each save uses the model and band at the time of entry.'
                : 'No saves recorded in this period. Save a simulated assessment in the doctor workspace to begin.'}
            </p>
            {months.map((m) => (
              <div className="trend-row" key={m.month}>
                <b>
                  {new Date(m.month + '-01T00:00Z').toLocaleDateString('en-GB', {
                    month: 'short',
                    year: 'numeric',
                    timeZone: 'UTC',
                  })}
                </b>
                <div className="trend-bar" aria-hidden="true">
                  {bands.map((b) => (
                    <i key={b} className={'mark-' + b} style={{ width: (m[b] / max) * 100 + '%' }} />
                  ))}
                </div>
                <strong>{total(m)}</strong>
                <small>
                  {m.low} low · {m.intermediate} intermediate · {m.high} high
                </small>
              </div>
            ))}
            <p className="graphSub">
              Edits count as additional saves. Deleting an assessment removes its history. Earlier records
              without a saved band and unsaved examples are excluded. Counts describe activity, not unique
              patients or clinical outcomes.
            </p>
          </section>
        </>
      )}
    </>
  )
}
