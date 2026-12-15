import { useState, type FormEvent } from 'react'
import { ArrowRight, Copy, ExternalLink } from 'lucide-react'
import { api, issue, useData, type S, type Hours } from '../../api'
import { ErrorBox, Steps, Wait } from '../../components/Common'
import { Schedule, Mode, steps } from '../onboarding/Setup'
import { Team } from './Team'
import { DiscoverySettings } from '../public/Catalog'
import { Services } from './Services'
import { Bookings } from './Bookings'
import { PaymentSettings } from './PaymentSettings'

function Profile({ b, hours, refresh }: { b: S['Business']; hours: S['Hours']; refresh: () => void }) {
  const [mode, setMode] = useState(b.mode),
    [shifts, set] = useState<Hours[]>(hours.business_hours),
    [message, done] = useState(''),
    [error, fail] = useState(''),
    [busy, pending] = useState(false)
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    pending(true)
    fail('')
    done('')
    try {
      await api('/admin/business', 'PUT', { mode, name: form.get('name'), address: form.get('address') })
      await api('/admin/hours', 'PUT', { business_hours: shifts, employee_hours: hours.employee_hours })
      refresh()
      done('Настройки сохранены')
    } catch (e) {
      fail(issue(e))
    } finally {
      pending(false)
    }
  }
  return (
    <form className="card stack narrow" onSubmit={save}>
      <label>
        Название бизнеса
        <input required maxLength={160} defaultValue={b.name} name="name" />
      </label>
      <Mode mode={mode} set={setMode} address={b.address} />
      <h3>Рабочие часы · Алматы</h3>
      <Schedule value={shifts} change={set} />
      <ErrorBox error={error} />
      <button disabled={busy}>Сохранить настройки</button>
      <span role="status">{message}</span>
    </form>
  )
}
export function AdminPage() {
  const profile = useData<S['Business']>('/admin/business'),
    catalog = useData<S['Service'][]>('/admin/services'),
    members = useData<S['TeamMember'][]>('/admin/team'),
    hours = useData<S['Hours']>('/admin/hours')
  const [tab, select] = useState('Календарь'),
    [step, next] = useState(1),
    [error, fail] = useState(''),
    [copied, copy] = useState(false),
    [busy, pending] = useState(false)
  const b = profile.data
  function refresh() {
    profile.reload()
    catalog.reload()
    members.reload()
    hours.reload()
    fail('')
  }
  if (!b || !catalog.data || !members.data || !hours.data)
    return <Wait state={[profile, catalog, members, hours].find((x) => x.error) || profile} />
  const team = members.data.filter((m) => m.role === 'employee')
  const page = b.published ? tab : steps[step],
    path = b.booking_path
  async function publish() {
    pending(true)
    try {
      await api('/admin/business/publish', 'POST')
      refresh()
      select('Календарь')
    } catch (e) {
      fail(issue(e))
    } finally {
      pending(false)
    }
  }
  async function share() {
    try {
      await navigator.clipboard.writeText(location.origin + path)
      copy(true)
      setTimeout(() => copy(false), 2200)
    } catch {
      fail('Ссылка для копирования — ' + location.origin + path)
    }
  }
  return (
    <>
      <DiscoverySettings />
      {b.published ? (
        <>
          <div className="spread">
            <h1>{b.name}</h1>
            <div className="row">
              <button onClick={share}>
                <Copy size={16} />
                {copied ? 'Скопировано' : 'Скопировать ссылку'}
              </button>
              <a className="link" target="_blank" rel="noreferrer" href={path}>
                Открыть <ExternalLink size={15} />
              </a>
            </div>
          </div>
          <nav>
            {['Календарь', 'Записи', 'Услуги', 'Команда', 'Оплата', 'Бизнес'].map((n) => (
              <button key={n} aria-pressed={n === tab} onClick={() => select(n)}>
                {n}
              </button>
            ))}
          </nav>
        </>
      ) : (
        <>
          <Steps step={step} labels={steps} />
          <h1>{page}</h1>
        </>
      )}
      {page === 'Услуги' && <Services items={catalog.data} refresh={refresh} />}
      {page === 'Команда' && (
        <Team team={team} services={catalog.data} hours={hours.data} refresh={refresh} />
      )}
      {page === 'Бизнес' && <Profile b={b} hours={hours.data} refresh={refresh} />}
      {page === 'Оплата' && <PaymentSettings />}
      {['Календарь', 'Записи'].includes(page) && (
        <Bookings team={team} calendar={page === 'Календарь'} />
      )}
      <ErrorBox error={error} />
      {!b.published && (
        <div className="spread foot">
          <button className="link" disabled={!step} onClick={() => next(step - 1)}>
            Назад
          </button>
          {step < 2 ? (
            <button disabled={step === 1 && !catalog.data.length} onClick={() => next(step + 1)}>
              {step === 1 ? 'Перейти к команде' : 'Перейти к услугам'}
              <ArrowRight size={17} />
            </button>
          ) : (
            <button disabled={busy || !team.length} onClick={publish}>
              Открыть запись
            </button>
          )}
        </div>
      )}
    </>
  )
}
