import { useState } from 'react'
import { Activity, ChartNoAxesCombined, Crosshair, Download, Search, Info, Target } from 'lucide-react'
import { useApp, Title, models, labels, Select, pct, Progress, csv, Empty, type Scores } from './common'
import { Bars, Tabs } from './assessment'
import { descriptions, groups, limits } from './features'

export function Guide() {
  const { data } = useApp()
  const [q, set] = useState(''),
    [tab, choose] = useState(0)
  const visible = data.keys
    .map((_, i) => i)
    .filter(
      (i) =>
        (!tab || (i >= groups[tab - 1].start && i < groups[tab - 1].end)) &&
        [data.keys[i], data.names[i], descriptions[i]]
          .join(' ')
          .toLowerCase()
          .includes(q.trim().toLowerCase()),
    )
  return (
    <>
      <Title title="Feature guide" sub="The 21 numeric inputs shared by both models.">
        <button
          className="btn"
          onClick={() =>
            csv(
              data.keys.join(',') + '\r\n' + Object.values(data.rows)[0].values.join(','),
              'Fetal-Health-Risk-Assessment-example',
            )
          }
        >
          <Download />
          CSV template
        </button>
      </Title>
      <div className="box pad line filters">
        <div className="searchBox">
          <Search />
          <input
            type="search"
            placeholder="Search features or codes"
            aria-label="Search features"
            value={q}
            onChange={(e) => set(e.target.value)}
          />
        </div>
        <Select label="Feature group" value={tab} change={(v) => choose(+v)}>
          <option value="0">All features</option>
          {groups.map((g, i) => (
            <option key={i} value={i + 1}>
              {g.name}
            </option>
          ))}
        </Select>
        <small>{visible.length} of 21 features</small>
      </div>
      <p className="note">
        <Info />
        The numeric ranges below are software input limits. They have no clinical interpretation.
      </p>
      <div className="guide">
        {visible.map((i) => {
          const { min, max, decimal } = limits(i)
          return (
            <section key={i} className="box">
              <div className="line">
                <span>{data.keys[i]}</span>
                <small>
                  {decimal ? 'Number' : 'Whole number'} · {min} to {max}
                </small>
              </div>
              <h3>{data.names[i]}</h3>
              <p>{descriptions[i]}</p>
            </section>
          )
        })}
      </div>
      {!visible.length && (
        <Empty title="No matching features" text="Try a different name or code.">
          <button
            className="btn"
            onClick={() => {
              set('')
              choose(0)
            }}
          >
            Clear filters
          </button>
        </Empty>
      )}
    </>
  )
}
function Classes({ value, change }: { value: number; change: (v: number) => void }) {
  return (
    <Select label="Explanation class" value={value} change={(v) => change(+v)}>
      {labels.map((label, i) => (
        <option key={i} value={i}>
          {label}
        </option>
      ))}
    </Select>
  )
}
function Grid({ matrix }: { matrix: number[][] }) {
  return (
    <section className="box">
      <div className="pad">
        <h2>Confusion matrix</h2>
        <p className="subtitle">Rows show dataset labels. Columns show predictions.</p>
      </div>
      <div className="scroll" role="region" aria-label="Confusion matrix table" tabIndex={0}>
        <table className="matrix">
          <thead>
            <tr>
              <th>Label</th>
              {labels.map((l) => (
                <th key={l}>{l}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, i) => (
              <tr key={i}>
                <td>{labels[i]}</td>
                {row.map((n, j) => (
                  <td key={j} style={{ background: i === j ? '#edfbf6' : n ? '#fff2f5' : 'white' }}>
                    {n}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
function Scoreboard({ m }: { m: Scores }) {
  const { data, model } = useApp()
  const [cls, set] = useState(0)
  const stats = [
    { label: 'Accuracy', v: m.accuracy, icon: Target, cls: 'violet' },
    { label: 'Macro-F1', v: m.macro, icon: ChartNoAxesCombined, cls: 'aqua' },
    { label: 'Balanced accuracy', v: m.balanced, icon: Crosshair, cls: 'amber' },
    { label: 'Pathological recall', v: m.recall[2], icon: Activity, cls: 'rose' },
  ]
  const importance = (model === 'cat' ? data.report : data.validation).importance[cls]
  return (
    <>
      <div className="line section focusLabel">
        <h2>{models[model]} · Held-out performance</h2>
        <small>474 segments</small>
      </div>
      <div className="stats section">
        {stats.map(({ label, v, icon: Icon, cls }) => (
          <div className="box stat" key={label}>
            <span className={'symbol ' + cls}>
              <Icon />
            </span>
            <span>
              <span>{label}</span>
              <strong>{pct(v)}</strong>
            </span>
          </div>
        ))}
      </div>
      <div className="pair section">
        <div>
          <Grid matrix={m.matrix} />
          <div className="box pad section">
            <h2>Probability quality</h2>
            <p className="subtitle">
              Multiclass Brier score {m.brier.toFixed(4)} · Log loss {m.loss.toFixed(4)}. Lower is better.{' '}
              {model === 'cat' &&
                'Temperature scaling slightly increased log loss from ' + m.raw_loss.toFixed(4) + '.'}
            </p>
          </div>
        </div>
        <div className="box pad">
          <div className="line">
            <h2>Mean absolute SHAP</h2>
            <Classes value={cls} change={set} />
          </div>
          <p className="subtitle">Largest contributions to the {labels[cls]} margin.</p>
          <Bars
            items={importance
              .map((v, i): [string, number] => [data.names[i], v])
              .sort((a, b) => b[1] - a[1])
              .slice(0, 8)}
          />
        </div>
      </div>
      <p className="note">
        <Info />
        These are exploratory results from one recording-grouped holdout. Independent patient-level
        validation is still needed.
      </p>
    </>
  )
}
function Experiments() {
  const {
    data: { validation: v },
  } = useApp()
  const [view, change] = useState('ablation')
  const isVote = view === 'ablation'
  const rows = isVote ? v.ablation : v.preprocessing
  const columns = [
    'Variant',
    'Macro-F1',
    'Balanced accuracy',
    'Pathological recall',
    'Brier score',
    ...(isVote ? ['Cutoff'] : []),
  ]
  return (
    <section className="box section">
      <div className="pad">
        <div className="line" style={{ flexWrap: 'wrap', gap: 12 }}>
          <h2>Model experiments</h2>
          <Select label="Experiment group" value={view} change={change}>
            <option value="ablation">Voting and calibration</option>
            <option value="preprocessing">Preprocessing</option>
          </Select>
        </div>
        <p className="subtitle">
          {isVote
            ? 'Exploratory results on 474 held-out segments. The tuned vote combines CatBoost, a forest with SMOTE and LightGBM. Cutoffs were selected using development predictions only. These experiments do not change the active model.'
            : 'Means over three grouped development folds with a random forest. None uses standard scaling and all features. Each other row changes one preprocessing or class-weight setting.'}
        </p>
        <p className="subtitle">
          Lower Brier scores indicate smaller probability errors. Recall uses the dataset label.
        </p>
      </div>
      <div className="scroll" role="region" aria-label="Model experiments table" tabIndex={0}>
        <table className="researchTable">
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.variant}>
                <td>{r.variant}</td>
                <td>{pct(r.macro)}</td>
                <td>{pct(r.balanced)}</td>
                <td>{pct(r.pathological)}</td>
                <td>{r.brier.toFixed(4)}</td>
                {isVote && <td>{r.threshold ? pct(r.threshold) : '—'}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {isVote && (
        <figure className="pad figure">
          <a href="/static/experiments.png" target="_blank" rel="noreferrer">
            <img
              id="experiments"
              src="/static/experiments.png"
              alt="Macro-F1 across three development folds and Pathological class reliability before and after calibration"
            />
          </a>
          <figcaption className="subtitle">
            The dashed line represents perfect agreement. Sparse bins can give unstable estimates. The
            development plot uses the three folds from the first repetition of the comparison.
          </figcaption>
        </figure>
      )}
    </section>
  )
}
function Validation() {
  const {
    data: { validation: v },
  } = useApp()
  const c = v.comparison
  return (
    <>
      <div className="box">
        <div className="pad">
          <h2>Repeated grouped validation</h2>
          <p className="subtitle">
            Mean ± sample standard deviation across two repetitions of three development folds. Each
            recording stays within one partition per split.
          </p>
        </div>
        <div className="scroll" role="region" aria-label="Repeated validation results table" tabIndex={0}>
          <table className="researchTable">
            <thead>
              <tr>
                {['Model', 'Macro-F1', 'Balanced accuracy', 'Pathological recall', 'ROC-AUC'].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(v.cv)
                .sort((a, b) => b[1].macro_mean - a[1].macro_mean)
                .map(([name, r]) => (
                  <tr key={name}>
                    <td>{name}</td>
                    {['macro', 'balanced', 'pathological', 'auc'].map((f) => (
                      <td key={f}>
                        {pct(r[f + '_mean'])} ± {pct(r[f + '_std'])}
                      </td>
                    ))}
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>
      <div className="pair section">
        <div className="box pad prose">
          <h2>Stack vs. Random Forest + SMOTE</h2>
          <p>
            The stack alone classified {c.win} held-out cases correctly. The forest alone classified{' '}
            {c.lose} correctly.
          </p>
          <h3>Macro-F1 difference</h3>
          <p>
            The 95% recording bootstrap interval for stack minus forest was{' '}
            {c.interval.map(pct).join(' to ')} across 2,000 resamples.
          </p>
          <h3>Paired tests</h3>
          <p>
            Exact McNemar p = {c.mcnemar.toFixed(3)} by segment. Wilcoxon p = {c.wilcoxon.toFixed(3)} for
            differences in correct counts per recording. These tests measure correctness. Segments within
            one recording may be correlated.
          </p>
        </div>
        <figure className="box pad figure">
          <h2>Stack confidence</h2>
          <p className="subtitle">Point size reflects the number of predictions in a bin.</p>
          <a href="/static/reliability.png" target="_blank" rel="noreferrer">
            <img
              src="/static/reliability.png"
              alt="Stack calibration comparing mean confidence to the fraction correct"
            />
          </a>
        </figure>
      </div>
      <Experiments />
    </>
  )
}
function Importance() {
  const {
    data,
    data: { validation: v },
  } = useApp()
  const [cls, set] = useState(0)
  return (
    <>
      <figure className="box pad figure">
        <div className="line">
          <h2>Stack SHAP distribution</h2>
          <Classes value={cls} change={set} />
        </div>
        <p className="subtitle">
          One dot per held-out segment. Color represents the feature value and horizontal position shows how
          it shifts the class margin.
        </p>
        <a href={'/static/swarm' + cls + '.png'} target="_blank" rel="noreferrer">
          <img
            id="swarm"
            src={'/static/swarm' + cls + '.png'}
            alt={'Contributions of the ten leading features to the ' + labels[cls] + ' prediction'}
          />
        </a>
      </figure>
      <div className="box section">
        <div className="pad">
          <h2>Permutation stability · Stack</h2>
          <p className="subtitle">
            Change in macro-F1 over six shuffles per feature. Spearman rank correlation with mean absolute
            SHAP is {v.rho.toFixed(3)}. Correlated features can share importance.
          </p>
        </div>
        <div className="scroll" role="region" aria-label="Permutation importance table" tabIndex={0}>
          <table>
            <thead>
              <tr>
                <th>Feature</th>
                <th>Mean drop</th>
                <th>Standard deviation</th>
              </tr>
            </thead>
            <tbody>
              {v.permutation
                .map((x, i) => ({ x, i }))
                .sort((a, b) => b.x - a.x)
                .map(({ x, i }) => (
                  <tr key={i}>
                    <td>{data.names[i]}</td>
                    <td>{pct(x)}</td>
                    <td>{pct(v.spread[i])}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  )
}
export function Research() {
  const {
    data: { report, validation },
    model,
  } = useApp()
  const [tab, set] = useState(0)
  const all = { ...report.results, ...validation.results }
  delete all['RF with SMOTE']
  delete all['RF without SMOTE']
  const rows = Object.entries(all).sort((a, b) => b[1].macro - a[1].macro)
  const active = model === 'cat' ? 'CatBoost' : 'Stack'
  const h = [
    'Model',
    'Accuracy',
    'Balanced accuracy',
    'Macro-F1',
    'Weighted F1',
    'Pathological recall',
    'MCC',
  ]
  const values = (s: Scores) => [s.accuracy, s.balanced, s.macro, s.weighted, s.recall[2]]
  return (
    <>
      <Title
        title="Model results"
        sub={`UCI Cardiotocography · ${report.development.toLocaleString()} development segments · ${report.test} held-out segments from ${report.test_groups} recordings`}
      >
        <button
          className="btn"
          onClick={() =>
            csv(
              [h.join(','), ...rows.map(([key, r]) => [key, ...values(r), r.mcc].join(','))].join('\r\n'),
              'Fetal-Health-Risk-Assessment-model-results',
            )
          }
        >
          <Download />
          Export results
        </button>
      </Title>
      <Tabs tab={tab} change={set} names={['Overview', 'Comparison', 'Validation', 'Stack explanations']} />
      {tab === 0 ? (
        <Scoreboard m={all[active]} />
      ) : tab === 2 ? (
        <Validation />
      ) : tab === 3 ? (
        <Importance />
      ) : (
        <section className="box">
          <div className="pad">
            <h2>Held-out comparison</h2>
            <p className="subtitle">
              Sorted by macro-F1. {rows[0][0]} scored highest. The active model is highlighted.
            </p>
          </div>
          <div className="scroll" role="region" aria-label="Holdout model comparison table" tabIndex={0}>
            <table className="researchTable">
              <thead>
                <tr>
                  {h.map((t) => (
                    <th key={t}>{t}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map(([key, r]) => (
                  <tr key={key} className={key === active ? 'activeModel' : ''}>
                    <td>{key}</td>
                    {values(r).map((v, i) => (
                      <td key={i}>
                        {i === 2 && <Progress value={v} />}
                        {pct(v)}
                      </td>
                    ))}
                    <td>{r.mcc.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  )
}

