import { useRef, useState } from 'react'
import Papa from 'papaparse'
import { Download, FileUp, X } from 'lucide-react'
import { Title, csv, ErrorLine, errorText } from './common'

const columns = Array.from({ length: 10 }, (_, i) => 'Q' + (i + 1))
function summarize(content: string) {
  const parsed = Papa.parse<string[]>(content.replace(/^\uFEFF/, ''), {
    header: false,
    delimiter: ',',
    skipEmptyLines: false,
  })
  const rows = parsed.data
  if (rows.at(-1)?.length === 1 && rows.at(-1)?.[0] === '') rows.pop()
  if (parsed.errors.length || rows[0]?.length !== 10 || rows[0]?.some((s, i) => s !== columns[i]))
    throw Error('Use the template with exactly Q1 through Q10 in order.')
  const scores = rows
    .slice(1)
    .map((row, j) => {
      if (row.length !== 10 || row.some((v) => !/^[1-5]$/.test(v.trim())))
        throw Error(`Check response row ${j + 2}. All ten answers must be whole numbers from 1 to 5.`)
      return 2.5 * row.reduce((s, x, i) => s + (i % 2 === 0 ? Number(x) - 1 : 5 - Number(x)), 0)
    })
    .sort((a, b) => a - b)
  const n = scores.length
  if (!n)
    throw Error('This file has no responses. Add complete, anonymous responses before calculating a score.')
  const mean = scores.reduce((s, x) => s + x, 0) / n
  const median = (scores[Math.floor((n - 1) / 2)] + scores[Math.floor(n / 2)]) / 2
  const sd = n > 1 ? Math.sqrt(scores.reduce((s, x) => s + (x - mean) ** 2, 0) / (n - 1)) : null
  return { n, mean, median, sd }
}
export function Usability() {
  const [summary, set] = useState<ReturnType<typeof summarize>>()
  const [error, fail] = useState('')
  const [busy, lock] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  async function load(file: File) {
    set(undefined)
    fail('')
    lock(true)
    try {
      if (file.size > 500000) throw Error('Please select a CSV smaller than 500 KB.')
      set(summarize(await file.text()))
    } catch (e) {
      fail(errorText(e))
    } finally {
      lock(false)
    }
  }
  function download() {
    if (summary)
      csv(
        'responses,mean,median,sample_sd\r\n' +
          [summary.n, summary.mean, summary.median, summary.sd ?? ''].join(','),
        'Fetal-Health-Risk-Assessment-SUS-summary',
      )
  }
  return (
    <>
      <Title
        title="Usability study"
        sub="Score anonymous System Usability Scale (SUS) responses after a supervised demo."
      >
        <button className="btn" onClick={() => csv(columns.join(',') + '\r\n', 'SUS-template')}>
          <Download /> Blank template
        </button>
      </Title>
      <div className="pair">
        <section className="box pad study-card">
          <h2>Session tasks</h2>
          <ol>
            <li>Sign in to a temporary doctor account.</li>
            <li>Create a simulated profile, import a CTG row and correct a validation error.</li>
            <li>Explain the class, confidence, index and limitations.</li>
            <li>Compare the models and inspect a SHAP explanation.</li>
            <li>Save, reopen and export a report. Remove test records and sign out.</li>
          </ol>
          <p>
            Record time, assistance and errors separately. Follow your approved study protocol and administer
            the original ten SUS questions in order. Use a separate file for each participant group.
          </p>
        </section>
        <section className="box pad study-card">
          <h2>Calculate SUS scores</h2>
          <p>
            Enter one anonymous response per row with ten integers from 1 to 5. Do not include names or
            identifiers.
          </p>
          <div className="sus-import">
            <FileUp />
            <b>Q1 to Q10 · CSV</b>
            <p>The file stays in this browser tab. Only aggregate results can be exported.</p>
            <input
              hidden
              ref={input}
              type="file"
              accept=".csv,text/csv"
              aria-label="Anonymous responses"
              onChange={(e) => {
                const f = e.target.files?.[0]
                e.target.value = ''
                if (f) void load(f)
              }}
            />
            <button className="btn primary" disabled={busy} onClick={() => input.current?.click()}>
              {busy ? 'Reading file…' : 'Select CSV'}
            </button>
          </div>
          {error ? <ErrorLine error={error} /> : !summary && <p>No survey results loaded.</p>}
        </section>
      </div>
      {summary && (
        <section className="box pad section study-card" aria-label="SUS summary">
          <div className="study-heading">
            <h2>Study summary</h2>
            <div className="tools">
              <button className="btn" onClick={download}>
                <Download /> Export summary
              </button>
              <button className="btn" onClick={() => set(undefined)}>
                <X />
                Clear
              </button>
            </div>
          </div>
          <div className="score-math" role="status">
            {[
              ['Responses', summary.n],
              ['Mean', summary.mean.toFixed(2)],
              ['Median', summary.median.toFixed(2)],
              ['Sample SD', summary.sd?.toFixed(2) ?? 'N/A'],
            ].map(([k, v]) => (
              <div key={k}>
                <small>{k}</small>
                <b>{v}</b>
              </div>
            ))}
          </div>
          <p>
            Scores range from 0 to 100. Interpret them as usability ratings, separate from model accuracy and
            clinical performance. Sample SD needs at least two responses.
          </p>
        </section>
      )}
      <section className="box pad section study-card">
        <h2>Scoring method</h2>
        <p>
          For odd-numbered questions subtract 1 from each answer. For even-numbered questions subtract the
          answer from 5. Multiply the sum by 2.5. An invalid response stops the calculation so you can check
          the source sheet.
        </p>
      </section>
    </>
  )
}
