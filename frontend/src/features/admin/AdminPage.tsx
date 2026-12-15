import { useState, type FormEvent } from 'react'
import { ArrowRight, Copy, ExternalLink } from 'lucide-react'
import { api, issue, useData, type S, type Hours } from '../../api'
import { ErrorBox, Steps, Wait } from '../../components/Common'
import { Schedule, Mode, stepKeys } from '../onboarding/Setup'
import { useI18n, type Key } from '../../i18n'
import { Team } from './Team'
import { DiscoverySettings } from '../public/Catalog'
import { Services } from './Services'
import { Bookings } from './Bookings'
import { PaymentSettings } from './PaymentSettings'

function Profile({ b, hours, refresh }: { b: S['Business']; hours: S['Hours']; refresh: () => void }) {
  const { t } = useI18n()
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
      done(t('admin.saved'))
    } catch (e) {
      fail(issue(e))
    } finally {
      pending(false)
    }
  }
  return (
    <form className="card stack narrow" onSubmit={save}>
      <label>
        {t('setup.businessName')}
        <input required maxLength={160} defaultValue={b.name} name="name" />
      </label>
      <Mode mode={mode} set={setMode} address={b.address} />
      <h3>{t('setup.hours')}</h3>
      <Schedule value={shifts} change={set} />
      <ErrorBox error={error} />
      <button disabled={busy}>{t('admin.saveSettings')}</button>
      <span role="status">{message}</span>
    </form>
  )
}
type Page = 'calendar' | 'bookings' | 'services' | 'team' | 'payment' | 'business'
const setupPages: Page[] = ['business', 'services', 'team']
const tabs: Page[] = ['calendar', 'bookings', 'services', 'team', 'payment', 'business']
export function AdminPage() {
  const { t } = useI18n()
  const profile = useData<S['Business']>('/admin/business'),
    catalog = useData<S['Service'][]>('/admin/services'),
    members = useData<S['TeamMember'][]>('/admin/team'),
    hours = useData<S['Hours']>('/admin/hours')
  const [tab, select] = useState<Page>('calendar'),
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
  const page: Page = b.published ? tab : setupPages[step],
    path = b.booking_path
  async function publish() {
    pending(true)
    try {
      await api('/admin/business/publish', 'POST')
      refresh()
      select('calendar')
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
      fail(t('admin.copyFailed', { url: location.origin + path }))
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
                {copied ? t('admin.copied') : t('admin.copyLink')}
              </button>
              <a className="link" target="_blank" rel="noreferrer" href={path}>
                {t('admin.open')} <ExternalLink size={15} />
              </a>
            </div>
          </div>
          <nav>
            {tabs.map((n) => (
              <button key={n} aria-pressed={n === tab} onClick={() => select(n)}>
                {t(('page.' + n) as Key)}
              </button>
            ))}
          </nav>
        </>
      ) : (
        <>
          <Steps step={step} labels={stepKeys.map((k) => t(k))} />
          <h1>{t(('page.' + page) as Key)}</h1>
        </>
      )}
      {page === 'services' && <Services items={catalog.data} refresh={refresh} />}
      {page === 'team' && (
        <Team team={team} services={catalog.data} hours={hours.data} refresh={refresh} />
      )}
      {page === 'business' && <Profile b={b} hours={hours.data} refresh={refresh} />}
      {page === 'payment' && <PaymentSettings />}
      {(page === 'calendar' || page === 'bookings') && (
        <Bookings team={team} calendar={page === 'calendar'} />
      )}
      <ErrorBox error={error} />
      {!b.published && (
        <div className="spread foot">
          <button className="link" disabled={!step} onClick={() => next(step - 1)}>
            {t('common.back')}
          </button>
          {step < 2 ? (
            <button disabled={step === 1 && !catalog.data.length} onClick={() => next(step + 1)}>
              {step === 1 ? t('admin.toTeam') : t('setup.toServices')}
              <ArrowRight size={17} />
            </button>
          ) : (
            <button disabled={busy || !team.length} onClick={publish}>
              {t('admin.publish')}
            </button>
          )}
        </div>
      )}
    </>
  )
}
