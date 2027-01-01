import { cuts } from '../rules.json'
import { WorkspaceBanner } from './workspaceBanner'
import { AssessmentDetection, pathMatch, referenceFilters, ReviewMark } from './pathology'
import { useEffect, useState, useRef } from 'react'
import { area, line, curveMonotoneX } from 'd3-shape'
import {
  ArrowRight,
  ArrowUpDown,
  ArrowUp,
  ArrowDown,
  ClipboardList,
  TriangleAlert,
  GitCompareArrows,
  Search,
  ChevronRight,
  ChevronLeft,
  FileText,
  Flag,
  Filter,
  Database,
  FolderHeart,
  Download,
  SlidersHorizontal,
  Info,
  Crosshair,
} from 'lucide-react'
import {
  useApp,
  Title,
  NewButton,
  Badge,
  Progress,
  Select,
  Empty,
  pct,
  average,
  labels,
  go,
  models,
  read,
  store,
  csv,
  formatDate,
  Pdf,
  type Entry,
} from './common'
function Scope() {
  const { mine, setMine, data } = useApp()
  return data.user ? (
    <Select
      label="Record set"
      icon={mine ? <FolderHeart /> : <Database />}
      value={mine ? 'mine' : 'uci'}
      change={(v) => {
        for (const k of ['filter', 'q', 'sort', 'page']) store(k)
        setMine(v === 'mine')
      }}
    >
      <option value="uci">CTG.xls</option>
      <option value="mine">My cases</option>
    </Select>
  ) : null
}
function Donut() {
  const { entries } = useApp()
  const [active, set] = useState<number | null>(null)
  const count = labels.map((_, i) => entries.filter(([, r]) => r.prediction === i).length)
  const n = entries.length
  let offset = 0
  return (
    <section className="box visual distribution">
      <h2>Prediction distribution</h2>
      <div className="donutWrap">
        <div className="donut">
          <svg viewBox="0 0 120 120" aria-label="Proportion of assessments in each predicted class">
            {count.map((v, i) => {
              const portion = (v / n) * 100,
                start = offset
              offset += portion
              const gap = portion === 100 ? 0 : Math.min(1, portion * 0.18)
              return v ? (
                <circle
                  key={i}
                  className={'c' + i}
                  cx="60"
                  cy="60"
                  r="51"
                  fill="none"
                  stroke="var(--color)"
                  strokeWidth="14"
                  opacity={active === null || active === i ? 1 : 0.32}
                  pathLength="100"
                  strokeDasharray={`${portion - gap} 100`}
                  strokeDashoffset={-start - gap / 2}
                  transform="rotate(-90 60 60)"
                  onMouseEnter={() => set(i)}
                  onMouseLeave={() => set(null)}
                  onClick={() => filterBy(String(i))}
                />
              ) : null
            })}
          </svg>
          <div>
            <strong>{active === null ? n : count[active]}</strong>
            <small>{active === null ? 'Total' : labels[active]}</small>
          </div>
        </div>
        <div className="legend">
          {labels.map((l, i) => (
            <button
              key={l}
              className={'c' + i}
              onMouseEnter={() => set(i)}
              onMouseLeave={() => set(null)}
              onFocus={() => set(i)}
              onBlur={() => set(null)}
              onClick={() => filterBy(String(i))}
            >
              <i />
              {l}
              <b>{count[i]}</b>
              <small>{pct(count[i] / n)}</small>
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}
function Confidence() {
  const { entries } = useApp()
  const [size, setSize] = useState(20),
    [idx, hover] = useState<number | null>(null)
  const ref = useRef<HTMLDivElement>(null)
  const [width, resize] = useState(500)
  useEffect(() => {
    const obs = new ResizeObserver(([e]) => resize(Math.max(150, e.contentRect.width)))
    obs.observe(ref.current!)
    return () => obs.disconnect()
  }, [])
  const n = entries.length,
    k = n < 20 ? 1 : Math.min(n, size)
  const groups = Array.from({ length: Math.ceil(n / k) }, (_, i) => {
    const group = entries.slice(i * k, (i + 1) * k)
    return {
      val: average(group.map(([, r]) => r.confidence)) * 100,
      range: k === 1 ? String(i + 1) : `${i * k + 1}–${i * k + group.length}`,
    }
  })
  const step = Math.max(5, Math.ceil((100 - Math.min(...groups.map((d) => d.val))) / 20) * 5)
  const h = 154,
    end = width - 19,
    left = 40,
    y = (val: number) => 10 + ((100 - val) * h) / (4 * step)
  const x = (i: number) =>
    groups.length === 1 ? (left + end) / 2 : left + ((end - left) * i) / (groups.length - 1)
  const points = groups.map(({ val }, i) => [x(i), y(val)] as [number, number])
  const last = points.length - 1,
    ticks = Math.min(Math.floor((end - left) / 65), last)
  const current = idx === null ? null : groups[idx]
  return (
    <section className="box visual">
      <div className="line">
        <h2>Model confidence</h2>
        {n >= 20 && (
          <Select
            label="Assessments per group"
            value={size}
            change={(s) => {
              setSize(Number(s))
              hover(null)
            }}
          >
            {[10, 20, 30].map((i) => (
              <option key={i} value={i}>
                Groups of {i}
              </option>
            ))}
          </Select>
        )}
      </div>
      <p className="graphSub">{k === 1 ? 'Confidence' : 'Mean confidence'} by assessment order</p>
      <div
        className="plot"
        ref={ref}
        tabIndex={0}
        aria-label="Confidence chart. Use arrow keys to inspect groups."
        role="group"
        onPointerMove={(e) =>
          hover(
            Math.max(
              0,
              Math.min(
                last,
                Math.round(
                  ((e.clientX - e.currentTarget.getBoundingClientRect().left - left) / (end - left)) * last,
                ),
              ),
            ),
          )
        }
        onPointerLeave={() => hover(null)}
        onFocus={() => hover(0)}
        onBlur={() => hover(null)}
        onKeyDown={(e) => {
          if (e.key.startsWith('Arrow')) {
            e.preventDefault()
            hover(
              Math.max(0, Math.min(last, (idx ?? 0) + (['ArrowLeft', 'ArrowDown'].includes(e.key) ? -1 : 1))),
            )
          }
        }}
      >
        <svg width="100%" height="198" aria-hidden="true">
          <defs>
            <linearGradient id="wash" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="#7464ff" stopOpacity=".29" />
              <stop offset="100%" stopColor="#7464ff" stopOpacity=".012" />
            </linearGradient>
          </defs>
          {[0, 1, 2, 3, 4].map((i) => (
            <g key={i}>
              <text x="0" y={14 + (i * h) / 4}>
                {100 - i * step}%
              </text>
              <line
                x1={left}
                x2={end}
                y1={10 + (i * h) / 4}
                y2={10 + (i * h) / 4}
                stroke="#dfe4ef"
                strokeDasharray="4 4"
              />
            </g>
          ))}
          <path
            d={
              area<[number, number]>()
                .x((p) => p[0])
                .y1((p) => p[1])
                .y0(h + 10)
                .curve(curveMonotoneX)(points) || ''
            }
            fill="url(#wash)"
          />
          <path
            d={line().curve(curveMonotoneX)(points) || ''}
            fill="none"
            stroke="var(--primary)"
            strokeWidth="2.6"
            strokeLinecap="round"
          />
          {points.map(([a, b], i) => (
            <circle
              key={i}
              cx={a}
              cy={b}
              r={last > 32 ? 1.6 : 3}
              fill="white"
              stroke="var(--primary)"
              strokeWidth="2"
            />
          ))}
          {Array.from({ length: ticks + 1 }, (_, j) => {
            const i = Math.round((j * last) / (ticks || 1))
            return (
              <text key={j} x={x(i)} textAnchor="middle" y="190">
                {(i + 1) * k > n ? n : (i + 1) * k}
              </text>
            )
          })}
          {current && idx !== null && (
            <g>
              <line
                x1={x(idx)}
                x2={x(idx)}
                y1={8}
                y2={h + 10}
                stroke="var(--primary)"
                strokeDasharray="4 3"
              />
              <circle
                cx={x(idx)}
                cy={y(current.val)}
                r="5"
                strokeWidth="2"
                stroke="white"
                fill="var(--primary)"
              />
            </g>
          )}
        </svg>
        {current && idx !== null && (
          <div
            className="tip"
            role="status"
            style={{
              left: Math.max(0, Math.min(width - 154, x(idx) + (x(idx) > width / 2 ? -163 : 12))),
              top: Math.min(116, y(current.val)),
            }}
          >
            Cases {current.range}
            <strong>{current.val.toFixed(1)}%</strong>
          </div>
        )}
      </div>
    </section>
  )
}
const indexBands = ['Low', 'Intermediate', 'High']
function indexBand(score: number) {
  return indexBands[score < cuts[0] ? 0 : score < cuts[1] ? 1 : 2]
}
const filters = [
  ['', 'All predictions'],
  ...labels.map((l, i) => [String(i), l]),
  ['low', 'Low confidence'],
  ['wrong', 'Label mismatch'],
  ['path-review', 'Pathological review'],
  ['path-reference', 'Pathological label'],
  ['class-hit', 'Model detected'],
  ['class-missed', 'Model missed'],
  ['class-false', 'Model false alarms'],
  ['path-hit', 'Review detected'],
  ['path-extra', 'Additional catches'],
  ['path-missed', 'Missed by both'],
  ['path-false', 'False flags'],
  ...indexBands.map((name) => ['band-' + name, name + ' index']),
]
export function filterBy(f: string) {
  store('filter', f)
  store('q')
  store('page')
  store('sort')
  go('cases')
}
export function Dashboard() {
  const { entries, mine, data } = useApp(),
    n = entries.length
  const flagged = entries.filter(([, r]) => r.pathologyReview).length
  const stats = [
    { label: 'Total assessments', icon: ClipboardList, value: n, cls: 'violet', to: '' },
    {
      label: 'Avg. confidence',
      icon: Crosshair,
      value: n ? pct(average(entries.map(([, r]) => r.confidence))) : '—',
      cls: 'aqua',
      to: 'confidence',
    },
    {
      label: 'Low confidence',
      icon: TriangleAlert,
      value: entries.filter(([, r]) => r.uncertain).length,
      cls: 'amber',
      to: 'low',
    },
    {
      label: 'Label mismatches',
      icon: GitCompareArrows,
      value: entries.filter(([, r]) => r.label !== r.prediction).length,
      cls: 'rose',
      to: 'wrong',
    },
  ]
  if (mine)
    stats[3] = {
      ...stats[3],
      label: 'Patient profiles',
      value: Object.keys(data.patients).length,
      to: 'patients',
    }
  return (
    <>
      <WorkspaceBanner role="doctor">
        <Title
          title="Dashboard"
          sub={
            mine
              ? 'Your saved assessments and simulated patient profiles.'
              : `${n.toLocaleString()} of ${data.report.counts.reduce((a, b) => a + b, 0).toLocaleString()} records held out for evaluation.`
          }
        >
          <Scope />
          <NewButton />
        </Title>
      </WorkspaceBanner>
      <div className="stats">
        {stats.map(({ label, icon: Icon, value, cls, to }) => (
          <button
            key={label}
            className="box stat"
            onClick={() => {
              if (to === 'patients') return go('patients')
              filterBy(to === 'confidence' ? '' : to)
              if (to === 'confidence') store('sort', '-confidence')
            }}
          >
            <span className={'symbol ' + cls}>
              <Icon />
            </span>
            <span>
              <span>{label}</span>
              <strong>{value}</strong>
            </span>
          </button>
        ))}
      </div>
      {n ? (
        <>
          <button className="box path-strip" onClick={() => filterBy('path-review')}>
            <Flag />
            <span>
              <b>Pathological review · {flagged} flagged</b>
              <small>Includes Pathological predictions and additional review flags. Unflagged records can still be missed.</small>
            </span>
            <ArrowRight />
          </button>
          <div className="graphs">
            <Confidence key={String(mine)} />
            <Donut />
          </div>
          <section className="box section">
            <div className="line pad">
              <h2>{mine ? 'Recently updated' : 'Assessment records'}</h2>
              <button className="link" onClick={() => filterBy('')}>
                View all <ArrowRight />
              </button>
            </div>
            <Records list={entries.slice(0, 6)} />
          </section>
        </>
      ) : (
        <div className="box section">
          <Empty
            title="Your library is empty"
            text="Start an assessment and save the result to see your own dashboard."
          >
            <NewButton />
          </Empty>
        </div>
      )}
    </>
  )
}
const headers = [
  ['id', 'Case ID'],
  ['bpm', 'Baseline FHR'],
  ['class', 'Prediction'],
  ['confidence', 'Confidence'],
  ['label', 'Dataset label'],
  ['score', 'Index / 100'],
]
export function Records({
  list,
  sort,
  change,
}: {
  list: Entry[]
  sort?: string
  change?: (v: string) => void
}) {
  const privateRows = !!list[0]?.[0].startsWith('MY')
  return (
    <div className="scroll records">
      <table>
        <thead>
          <tr>
            {headers.map(([key, label]) => {
              if (privateRows && key === 'label') {
                key = 'patient'
                label = 'Patient'
              }
              const chosen = sort?.replace('-', '') === key,
                Icon = chosen ? (sort?.startsWith('-') ? ArrowDown : ArrowUp) : ArrowUpDown
              return (
                <th key={key} aria-sort={chosen ? (sort === key ? 'ascending' : 'descending') : undefined}>
                  {change ? (
                    <button onClick={() => change(sort === key ? '-' + key : key)}>
                      {label}
                      <Icon />
                    </button>
                  ) : (
                    label
                  )}
                </th>
              )
            })}
            <th aria-label="Actions" />
          </tr>
        </thead>
        <tbody>
          {list.map(([id, r]) => (
            <tr
              data-id={id}
              key={id}
              onClick={(e) => {
                if (!(e.target as Element).closest('a,button')) go(id)
              }}
            >
              <td>
                <a className="caseId" href={'#' + id}>
                  <FileText />
                  {id}
                </a>
                {r.updated && <small className="updated">{formatDate(r.updated)}</small>}
              </td>
              <td>
                {r.values[0]} <small>bpm</small>
              </td>
              <td>
                <Badge i={r.prediction} />
                <ReviewMark row={r} />
              </td>
              <td>
                <div className={'conf ' + (r.uncertain ? 'c1' : '')}>
                  <Progress value={r.confidence} />
                  {pct(r.confidence)}
                </div>
              </td>
              <td>
                {privateRows ? (
                  r.patient ? (
                    <a className="link" href={'#' + r.patient}>
                      {r.patient}
                    </a>
                  ) : (
                    'Unassigned'
                  )
                ) : (
                  <span className={r.prediction !== r.label ? 'mismatch' : ''}>{labels[r.label!]}</span>
                )}
              </td>
              <td>
                {r.score.toFixed(1)} <small className="record-band">{indexBand(r.score)}</small>
              </td>
              <td>
                <div className="tools">
                  <Pdf small id={id} row={r} />
                  <a aria-label={'Open ' + id} href={'#' + id} className="iconBtn">
                    <ChevronRight />
                  </a>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
export function Library() {
  const { entries, data, mine, model } = useApp()
  const savedFilter = read('filter') || ''
  const [q, setQ] = useState(read('q') || ''),
    [filter, setFilter] = useState(mine && referenceFilters.includes(savedFilter) ? '' : savedFilter)
  const [sort, setSort] = useState(read('sort') || ''),
    [page, setPage] = useState(Number(read('page')) || 0)
  const size = 12
  useEffect(() => {
    store('q', q)
    store('filter', filter)
    store('sort', sort)
    store('page', String(page))
  }, [q, filter, sort, page])
  const list = entries.filter(
    ([id, r]) =>
      (id + ' ' + (r.patient || '')).includes(q.toUpperCase().trim()) &&
      (!filter ||
        String(r.prediction) === filter ||
        (filter === 'low' && r.uncertain) ||
        pathMatch(r, filter) ||
        filter === 'band-' + indexBand(r.score) ||
        (filter === 'wrong' && r.label !== undefined && r.label !== r.prediction)),
  )
  const by = sort.replace('-', '')
  const val = ([id, r]: Entry) =>
    (
      ({
        id,
        bpm: r.values[0],
        class: r.prediction,
        confidence: r.confidence,
        score: r.score,
        label: r.label,
        patient: r.patient,
      }) as Record<string, string | number>
    )[by] ?? ''
  if (by)
    list.sort((a, b) => (sort.startsWith('-') ? -1 : 1) * (val(a) < val(b) ? -1 : val(a) > val(b) ? 1 : 0))
  const n = list.length,
    last = Math.max(0, Math.ceil(n / size) - 1),
    current = Math.min(page, last),
    start = current * size
  function reset() {
    setPage(0)
    setQ('')
    setFilter('')
    setSort('')
  }
  function exportCsv() {
    const out = [
      [
        'case_id',
        'model',
        'prediction',
        'confidence',
        'index',
        'dataset_label',
        'patient',
        ...data.keys,
        'index_band',
        'low_confidence_flag',
        'pathological_review_flag',
        'review_score_0_to_100',
        'review_cutoff_0_to_100',
      ],
      ...list.map(([id, r]) => [
        id,
        models[model],
        labels[r.prediction],
        r.confidence,
        r.score,
        labels[r.label!] || '',
        r.patient || '',
        ...r.values,
        indexBand(r.score),
        r.uncertain ? 'yes' : 'no',
        r.pathologyReview ? 'yes' : 'no',
        (100 * r.pathologyScore).toFixed(4),
        (100 * data.pathology.cutoff).toFixed(4),
      ]),
    ]
    csv(out.map((a) => a.join(',')).join('\r\n'), 'Fetal-Health-Risk-Assessment-' + model)
  }
  return (
    <>
      <Title
        title="Assessments"
        sub={
          mine
            ? 'Your saved CTG inputs, scored by the active model.'
            : 'Combined review includes Pathological predictions and additional review flags.'
        }
      >
        <Scope />
        <NewButton />
      </Title>
      {!mine && (
        <AssessmentDetection filter={filter} select={(key) => {
          setQ('')
          setFilter(key)
          setPage(0)
          setSort('')
        }} />
      )}
      <div className="box">
        <div className="line pad filters">
          <div className="searchBox">
            <Search />
            <input
              type="search"
              aria-label="Filter records by ID"
              placeholder={mine ? 'Case or patient ID' : 'Search by case ID'}
              value={q}
              onChange={(e) => {
                setQ(e.target.value)
                setPage(0)
              }}
            />
          </div>
          <Select
            value={filter}
            change={(v) => {
              setFilter(v)
              setPage(0)
            }}
            icon={<Filter />}
            label="Filter assessments"
          >
            {filters
              .filter(([v]) => !mine || !referenceFilters.includes(v))
              .map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
          </Select>
          <div className="mobileSort">
            <Select
              label="Sort cases"
              icon={<SlidersHorizontal />}
              value={sort}
              change={(v) => {
                setSort(v)
                setPage(0)
              }}
            >
              <option value="">Default order</option>
              {headers
                .filter(([k]) => !mine || k !== 'label')
                .flatMap(([key, l]) => [
                  <option key={key} value={key}>
                    {l} ↑
                  </option>,
                  <option key={'-' + key} value={'-' + key}>
                    {l} ↓
                  </option>,
                ])}
            </Select>
          </div>
          <button disabled={!n} className="btn" onClick={exportCsv}>
            <Download />
            Export CSV
          </button>
        </div>
        {n ? (
          <Records
            list={list.slice(start, start + size)}
            sort={sort}
            change={(s) => {
              setPage(0)
              setSort(s)
            }}
          />
        ) : (
          <Empty
            title={entries.length ? 'No matching records' : 'No saved cases'}
            text={
              entries.length
                ? 'Try another case ID or a different filter.'
                : 'Save an assessment to add it to your library.'
            }
          >
            {entries.length ? (
              <button onClick={reset} className="btn">
                Clear filters
              </button>
            ) : (
              <NewButton />
            )}
          </Empty>
        )}
        {!!n && (
          <div className="line pad pagination">
            <span aria-live="polite">
              {start + 1}–{Math.min(start + size, n)} of {n} records
            </span>
            <div className="tools">
              <button className="btn" disabled={current === 0} onClick={() => setPage(current - 1)}>
                <ChevronLeft />
                Previous
              </button>
              <button className="btn" disabled={current === last} onClick={() => setPage(current + 1)}>
                Next
                <ChevronRight />
              </button>
            </div>
          </div>
        )}
      </div>
      <p className="note">
        <Info />
        Low confidence means the highest class probability is below {data.cutoff * 100}%. The experimental
        index is not a clinical risk estimate.
      </p>
    </>
  )
}
