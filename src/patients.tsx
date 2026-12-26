import { useState, type FormEvent } from 'react'
import { UserPlus, UserRound, Trash2, Pencil, ChevronRight, Search } from 'lucide-react'
import { Records } from './overview'
import {
  useApp,
  Title,
  Confirm,
  Dialog,
  api,
  errorText,
  Back,
  NewButton,
  Empty,
  ErrorLine,
  go,
  formatDate,
  Spinner,
} from './common'

export function PatientForm({
  id,
  close,
  done,
}: {
  id?: string
  close: () => void
  done: (id: string) => void
}) {
  const { data, refresh, notify } = useApp()
  const p = id ? data.patients[id] : null
  const [busy, lock] = useState(false),
    [error, fail] = useState('')
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    lock(true)
    const fields = new FormData(e.currentTarget)
    try {
      const { key } = await api<{ key: string }>(
        'patient',
        { key: id, age: Number(fields.get('age')) || null, weeks: Number(fields.get('weeks')) || null },
        data.user,
      )
      await refresh()
      notify(id ? 'Profile updated' : 'Created ' + key)
      done(key)
      close()
    } catch (e) {
      fail(errorText(e))
      lock(false)
    }
  }
  return (
    <Dialog title={id ? 'Edit ' + id : 'Add simulated patient'} close={() => !busy && close()}>
      <p>
        {id ? 'Change the simulation details.' : 'The app will assign a patient ID.'} Both fields are optional
        and excluded from predictions. Use fictional information only.
      </p>
      <form className="stack" onSubmit={submit}>
        <label>
          Age in years
          <input data-focus min="1" max="120" name="age" type="number" defaultValue={p?.age ?? ''} />
        </label>
        <label>
          Gestational weeks at enrollment
          <input type="number" name="weeks" min="1" max="50" defaultValue={p?.weeks ?? ''} />
        </label>
        <ErrorLine error={error} />
        <button className="btn primary" disabled={busy}>
          {busy && <Spinner />}
          {id ? 'Save changes' : 'Create patient'}
        </button>
      </form>
    </Dialog>
  )
}
export function Patients() {
  const { data, path, refresh, notify } = useApp()
  const [modal, set] = useState(''),
    [q, search] = useState('')
  const id = path === 'patients' ? undefined : path,
    p = id ? data.patients[id] : null
  const list = Object.entries(data.rows).filter(([, r]) => r.patient)
  const matches = Object.entries(data.patients).filter(([key]) => key.includes(q.toUpperCase().trim()))
  const history = list.filter(([, r]) => r.patient === id)
  const add = (
    <button className="btn primary" onClick={() => set('edit')}>
      <UserPlus />
      Add patient
    </button>
  )
  return (
    <>
      {id && p ? (
        <>
          <Back to="patients">Patients</Back>
          <Title title={id} sub={'Simulated patient · Added ' + formatDate(p.created)}>
            <button className="btn" onClick={() => set('edit')}>
              <Pencil />
              Edit profile
            </button>
            <button aria-label="Delete patient" className="btn" onClick={() => set('delete')}>
              <Trash2 />
            </button>
            <NewButton patient={id} />
          </Title>
          <section className="box pad profile">
            <span>
              Age <b>{p.age ? p.age + ' years' : 'Not set'}</b>
            </span>
            <span>
              Gestation at enrollment <b>{p.weeks ? p.weeks + ' weeks' : 'Not set'}</b>
            </span>
            <span>
              Assessments <b>{history.length}</b>
            </span>
          </section>
          <div className="box section">
            <h2 className="pad">Assessment history</h2>
            {history.length ? (
              <Records list={history} />
            ) : (
              <Empty
                title="No linked assessments"
                text="Start a new assessment for this profile, or edit a saved case to link it."
              />
            )}
          </div>
        </>
      ) : (
        <>
          <Title
            title="Patients"
            sub="Simulated profiles in your private workspace. Never enter real patient data."
          >
            {add}
          </Title>
          <section className="box">
            <div className="line pad filters">
              <h2>Patient profiles</h2>
              <div className="searchBox">
                <Search />
                <input
                  type="search"
                  aria-label="Search patient IDs"
                  value={q}
                  placeholder="Search by patient ID"
                  onChange={(e) => search(e.target.value)}
                />
              </div>
            </div>
            {matches.length ? (
              matches.map(([key, r]) => (
                <a className="person" href={'#' + key} key={key}>
                  <strong className="caseId">
                    <UserRound />
                    {key}
                  </strong>
                  <span>{r.age ? r.age + ' years' : 'Age not set'}</span>
                  <span>{r.weeks ? r.weeks + ' weeks at enrollment' : 'Gestation not set'}</span>
                  <span>Assessments · {list.filter(([, v]) => v.patient === key).length}</span>
                  <ChevronRight />
                </a>
              ))
            ) : (
              <Empty
                title={q ? 'No matching patients' : 'Create your first simulated profile'}
                text={
                  q
                    ? 'Try another ID.'
                    : 'Every profile has a generated ID. Age and gestational weeks are optional.'
                }
              >
                {!q && add}
              </Empty>
            )}
          </section>
        </>
      )}
      {modal === 'edit' && <PatientForm id={id} close={() => set('')} done={(key) => go(key)} />}
      {modal === 'delete' && (
        <Confirm
          title={'Delete ' + id + '?'}
          text="This removes the simulated profile permanently. Its assessments will remain in My cases without a patient link."
          close={() => set('')}
          action={async () => {
            await api('patient', { key: id, delete: true }, data.user)
            await refresh()
            go('patients', true)
            notify('Profile deleted')
          }}
        />
      )}
    </>
  )
}
