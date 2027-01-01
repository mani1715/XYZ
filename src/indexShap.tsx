import { useState } from 'react'
import { ArrowDown, ArrowRight, ArrowUp, ChevronDown, Languages, Sparkles } from 'lucide-react'
import { labels, read, store, useApp, type Result } from './common'
import './indexShap.css'

type Factor = NonNullable<Result['indexShap']>['factors'][number]

// Same order as the 21 CTG inputs. Width and both endpoints share one effect.
const telugu = [
  'బిడ్డ ప్రాథమిక గుండె వేగం',
  'గుండె వేగం పెరిగిన సందర్భాలు',
  'బిడ్డ కదలికలు',
  'గర్భాశయ సంకోచాలు',
  'గుండె వేగం స్వల్పంగా తగ్గిన సందర్భాలు',
  'గుండె వేగం తీవ్రంగా తగ్గిన సందర్భాలు',
  'గుండె వేగం ఎక్కువసేపు తగ్గిన సందర్భాలు',
  'స్వల్పకాలిక వైవిధ్యం అసాధారణంగా ఉన్న సమయం',
  'సగటు స్వల్పకాలిక వైవిధ్యం',
  'దీర్ఘకాలిక వైవిధ్యం అసాధారణంగా ఉన్న సమయం',
  'సగటు దీర్ఘకాలిక వైవిధ్యం',
  'హిస్టోగ్రామ్ పరిధి',
  '',
  '',
  'హిస్టోగ్రామ్ శిఖరాల సంఖ్య',
  'హిస్టోగ్రామ్‌లో ఖాళీ గడులు',
  'హిస్టోగ్రామ్‌లో ఎక్కువసార్లు కనిపించిన విలువ',
  'హిస్టోగ్రామ్ సగటు',
  'హిస్టోగ్రామ్ మధ్యగత విలువ',
  'హిస్టోగ్రామ్‌లో విలువల వ్యత్యాసం',
  'హిస్టోగ్రామ్ వంపు',
]
const bands: Record<string, string> = { Low: 'తక్కువ', Intermediate: 'మధ్యస్థ', High: 'ఎక్కువ' }
function nameOf(f: Factor, te: boolean) {
  return te ? telugu[f.indices[0]] : f.name
}
function magnitude(x: number) {
  return x !== 0 && Math.abs(x) < 0.05 ? '<0.05' : Math.abs(x).toFixed(1)
}
function points(x: number, te: boolean) {
  return (x > 0 ? '+' : x < 0 ? '−' : '') + magnitude(x) + (te ? ' పాయింట్లు' : ' pts')
}

function Narrative({ r, te }: { r: Result; te: boolean }) {
  if (!r.indexShap) return null
  const { base, factors } = r.indexShap
  const net = r.score - base
  const top = factors[0]
  const near = Math.abs(net) < 0.05
  const lead = nameOf(top, te)
  const high = top.points > 0
  const column = top.indices[0]
  const rate = column >= 1 && column <= 6
  const scaled = +(r.values[column] * 600).toPrecision(3)
  const display = rate
    ? te
      ? `10 నిమిషాలకు సుమారు ${scaled}`
      : `about ${scaled} per 10 min`
    : te
      ? top.value.replace(' to ', ' నుంచి ').replace('width', 'వెడల్పు')
      : top.value
  if (te)
    return (
      <p className="why-text">
        ఈ కేసు సూచిక <b>{r.score.toFixed(1)}/100</b> ({bands[r.band]}). ఇది మోడల్ సగటు ({base.toFixed(1)}){' '}
        {near ? 'దగ్గరగా ఉంది.' : `కంటే ${magnitude(net)} పాయింట్లు ${net > 0 ? 'ఎక్కువ' : 'తక్కువ'}.`}
        {Math.abs(top.points) >= 0.05 && (
          <>
            {' '}
            అత్యధిక ప్రభావం చూపిన అంశం <b>{lead}</b> ({display}). దీని వల్ల మోడల్ సూచిక సుమారు{' '}
            <b>
              {magnitude(top.points)} పాయింట్లు {high ? 'పెరిగింది' : 'తగ్గింది'}
            </b>
            .
          </>
        )}
      </p>
    )
  return (
    <p className="why-text">
      The{' '}
      <b>
        {r.band.toLowerCase()} index of {r.score.toFixed(1)}
      </b>{' '}
      is {near ? 'close to' : `${magnitude(net)} points ${net > 0 ? 'above' : 'below'}`} the model average of{' '}
      {base.toFixed(1)}.
      {Math.abs(top.points) >= 0.05 && (
        <>
          {' '}
          The largest change came from <b>{lead.toLowerCase()}</b> ({display}). SHAP estimates this{' '}
          {high ? 'raised' : 'lowered'} the index by <b>{magnitude(top.points)} points</b>.
        </>
      )}
    </p>
  )
}

function FactorRow({ factor: f, te, scale }: { factor: Factor; te: boolean; scale?: number }) {
  const { data } = useApp()
  const up = f.points > 0
  const Icon = up ? ArrowUp : f.points < 0 ? ArrowDown : null
  const med = te ? 'మధ్యగత విలువ' : 'Median'
  const value = te ? f.value.replace(' to ', ' నుంచి ').replace('width', 'వెడల్పు') : f.value
  const typical = te ? f.typical.replace('width', 'వెడల్పు') : f.typical
  return (
    <li className={'driver ' + (up ? 'raises' : f.points < 0 ? 'lowers' : 'flat')}>
      <div>
        <strong>{nameOf(f, te)}</strong>
        {scale !== undefined && (
          <small className="driver-code">{f.indices.map((i) => data.keys[i]).join(' · ')}</small>
        )}
        <small>
          {te ? 'ఇన్‌పుట్' : 'Input'} <b>{value}</b> <span>·</span> {med} {typical}
        </small>
      </div>
      {scale !== undefined && (
        <div className="effect-track" aria-hidden="true">
          <i style={{ width: (Math.abs(f.points) / scale) * 50 + '%' }} />
        </div>
      )}
      <b className="point-chip">
        {Icon && <Icon aria-hidden="true" />}
        {points(f.points, te)}
      </b>
    </li>
  )
}

export function IndexShap({ r, show }: { r: Result; show?: () => void }) {
  const [te, setTe] = useState(() => read('explanation-language') === 'te')
  const [all, expand] = useState(false)
  const { data } = useApp()
  const heading = (
    <div className="why-title">
      <h2>
        <Sparkles aria-hidden="true" />
        {te ? 'AI వివరణ' : 'AI explanation'} <span>SHAP</span>
      </h2>
      <button
        className="language"
        type="button"
        lang={te ? 'en' : 'te'}
        onClick={() => {
          store('explanation-language', te ? 'en' : 'te')
          setTe(!te)
        }}
      >
        <Languages aria-hidden="true" />
        {te ? 'English' : 'తెలుగు'}
      </button>
    </div>
  )
  // During an upgrade the static bundle may be newer than the running API.
  // Raw class SHAP is still valid, but cannot be converted to index points.
  if (!r.indexShap) {
    if (!show) return null
    const cls = labels[r.prediction]
    const terms = r.effects
      .map((effect, i) => ({ effect, i }))
      .sort((a, b) => Math.abs(b.effect) - Math.abs(a.effect))
      .slice(0, 3)
    return (
      <section className="box pad why class-only" lang={te ? 'te' : 'en'}>
        {heading}
        <p className="why-text">
          {te
            ? `ఈ సర్వర్‌లో ${cls} వర్గానికి సంబంధించిన SHAP విలువలు మాత్రమే అందుబాటులో ఉన్నాయి. ఇవి 100 పాయింట్ల సూచికకు సంబంధించినవి కావు.`
            : `This server provides SHAP for the raw ${cls} class score only. The 0–100 index breakdown is unavailable here.`}
        </p>
        <ul className="factor-list">
          {terms.map(({ effect, i }) => (
            <li className="driver" key={i}>
              <div>
                <strong>{te ? telugu[i] || data.names[i] : data.names[i]}</strong>
                <small>
                  {te ? 'ఇన్‌పుట్' : 'Input'} {r.values[i]} ·{' '}
                  {effect === 0
                    ? te
                      ? 'మార్పు లేదు'
                      : 'No change'
                    : effect > 0
                      ? te
                        ? `${cls} స్కోరు పెరిగింది`
                        : `Raised the ${cls} score`
                      : te
                        ? `${cls} స్కోరు తగ్గింది`
                        : `Lowered the ${cls} score`}
                </small>
              </div>
              <b className="point-chip">
                {effect > 0 ? '+' : ''}
                {effect.toFixed(3)}
              </b>
            </li>
          ))}
        </ul>
        <button className="link why-open" onClick={show}>
          {te ? 'వర్గ వివరణ చూడండి' : 'See class explanation'} <ArrowRight />
        </button>
      </section>
    )
  }
  const { base, referenceCount, factors, highlights } = r.indexShap
  const visible = show ? highlights.map((i) => factors[i]) : all ? factors : factors.slice(0, 6)
  const total = (sign: number) => factors.reduce((s, f) => s + Math.max(0, sign * f.points), 0)
  const count = referenceCount.toLocaleString('en-US')
  return (
    <section className={'box pad why' + (show ? '' : ' why-full')} lang={te ? 'te' : 'en'}>
      {heading}
      <Narrative r={r} te={te} />
      {!show && r.pathologyShap && (
        <div className="review-shap">
          <h3>{te ? 'పాథలాజికల్ సమీక్ష స్కోరు' : 'Pathological review score'} · {r.pathologyModel}</h3>
          <p>
            {te
              ? `స్కోరు ${(100 * r.pathologyScore).toFixed(2)}/100. సమీక్షకు పరిమితి ${(100 * r.pathologyCutoff).toFixed(2)}. ఇది వేరే మోడల్ స్కోరు. ఇది వైద్యపరమైన ప్రమాద శాతం కాదు.`
              : `Score ${(100 * r.pathologyScore).toFixed(2)}/100 · Cutoff ${(100 * r.pathologyCutoff).toFixed(2)}. This separate score is not a clinical probability.`}
          </p>
          <p>{te
            ? `అత్యధిక ప్రభావం చూపిన మూడు అంశాలు. ${r.pathologyShap.referenceCount} ఉదాహరణల సగటు ${r.pathologyShap.base.toFixed(2)} పాయింట్లు.`
            : `Three largest SHAP effects on the separate score, relative to a mean of ${r.pathologyShap.base.toFixed(2)} across ${r.pathologyShap.referenceCount} development records.`}</p>
          {r.pathologyShap.factors.slice(0, 3).map(f => (
            <p key={f.name}>{nameOf(f, te)} ({f.value}) <b>{points(f.points, te)}</b></p>
          ))}
        </div>
      )}
      {!show && (
        <div className="score-math">
          {[
            [te ? 'మోడల్ సగటు' : 'Model average', base.toFixed(1)],
            [te ? 'పెంచినవి' : 'Increases', '+' + total(1).toFixed(1)],
            [te ? 'తగ్గించినవి' : 'Decreases', '−' + total(-1).toFixed(1)],
            [te ? 'తుది సూచిక' : 'Final index', r.score.toFixed(1)],
          ].map(([label, amount]) => (
            <div key={label}>
              <small>{label}</small>
              <b>{amount}</b>
            </div>
          ))}
        </div>
      )}
      <ul className="factor-list">
        {visible.map((f) => (
          <FactorRow
            key={f.name}
            factor={f}
            te={te}
            scale={show ? undefined : Math.abs(factors[0].points) || 1}
          />
        ))}
      </ul>
      {show ? (
        <button className="link why-open" onClick={show}>
          {te ? 'అన్ని ప్రభావాలు చూడండి' : 'See full SHAP breakdown'} <ArrowRight />
        </button>
      ) : (
        <button className="link why-open" aria-expanded={all} onClick={() => expand(!all)}>
          {all
            ? te
              ? 'తక్కువ చూపించు'
              : 'Show fewer factors'
            : te
              ? `మొత్తం ${factors.length} ప్రభావాలు చూడండి`
              : `Show all ${factors.length} factors`}{' '}
          <ChevronDown />
        </button>
      )}
      <p className="why-note">
        {te
          ? 'ఇవి మోడల్ సూచికలో అంచనా వేసిన మార్పులు. ఇవి వైద్యపరమైన ప్రమాద శాతం లేదా కారణాలు కావు.'
          : 'These are estimated changes in model points. They do not establish medical causes or a probability of harm.'}
      </p>
      {!show && (
        <details className="method">
          <summary>{te ? 'ఈ లెక్క ఎలా వచ్చింది?' : 'How was this calculated?'}</summary>
          {te ? (
            <>
              <p>
                మోడల్ తయారీకి ఉపయోగించిన {count} రికార్డుల సగటు సూచికతో పోల్చాం. ప్రతి రికార్డులో ఇన్‌పుట్‌లను ఒక క్రమంలో, ఆపై వ్యతిరేక
                క్రమంలో మార్చి సూచికలో వచ్చిన మార్పులను సగటు చేశాం.
              </p>
              <p>
                మధ్యగత విలువ కేవలం పోలిక కోసం. హిస్టోగ్రామ్ కనిష్ఠం, గరిష్ఠం, వెడల్పును కలిపి లెక్కించాం. ఇన్‌పుట్‌ల మధ్య సంబంధాల వల్ల
                అంచనాలు మారవచ్చు. రౌండింగ్ వల్ల చిన్న తేడాలు రావచ్చు.
              </p>
            </>
          ) : (
            <>
              <p>
                Grouped permutation SHAP starts from the model’s average index across {count} development
                records. For each record we substitute this case’s inputs in a random order and the reverse
                order, then average each change in points.
              </p>
              <p>
                The median provides context for each input. It is not a clinical threshold. Histogram width,
                minimum and maximum move together, so 21 inputs give 19 factors. Correlated inputs can share
                effects and some combinations may be unrealistic. Displayed values are rounded.
              </p>
            </>
          )}
        </details>
      )}
    </section>
  )
}
