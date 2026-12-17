import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react'
import {
  ArrowRight,
  Camera,
  Clock,
  Copy,
  ExternalLink,
  Calendar,
  ClipboardList,
  Users,
  Scissors,
  UsersRound,
  CreditCard,
  Settings,
  MapPin,
  Phone,
} from 'lucide-react'
import { api, apiBase, issue, useData, type S, type Hours } from '../../api'
import { ErrorBox, Steps, Wait, Breadcrumb, PageHeader, ProfileIcon } from '../../components/Common'
import { Schedule, Mode, stepKeys } from '../onboarding/Setup'
import { useI18n, type Key } from '../../i18n'
import { Team } from './Team'
import { DiscoverySettings } from '../public/Catalog'
import { Services } from './Services'
import { Bookings } from './Bookings'
import { PaymentSettings } from './PaymentSettings'
import { Clients } from './Clients'

function Profile({ b, hours, refresh }: { b: S['Business']; hours: S['Hours']; refresh: () => void }) {
  const { t } = useI18n()
  const [mode, setMode] = useState(b.mode),
    [shifts, set] = useState<Hours[]>(hours.business_hours),
    [message, done] = useState(''),
    [error, fail] = useState(''),
    [busy, pending] = useState(false)
  const [photo, setPhoto] = useState(b.photo_url)
  const [photoBusy, photoPending] = useState(false)
  const [photoMessage, photoDone] = useState('')
  const [photoError, photoFail] = useState('')
  const file = useRef<HTMLInputElement>(null)
  useEffect(() => setPhoto(b.photo_url), [b.photo_url])
  async function uploadPhoto(e: ChangeEvent<HTMLInputElement>) {
    const chosen = e.target.files?.[0]
    e.target.value = ''
    if (!chosen) return
    photoFail('')
    photoDone('')
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(chosen.type)) {
      photoFail(t('profile.photoType'))
      return
    }
    if (chosen.size > 2 * 1024 * 1024) {
      photoFail(t('profile.photoTooBig'))
      return
    }
    photoPending(true)
    try {
      const data = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader()
        reader.onload = () => resolve(String(reader.result).split(',')[1] || '')
        reader.onerror = () => reject(new Error('read'))
        reader.readAsDataURL(chosen)
      })
      const updated = await api<S['Business']>('/admin/business/photo', 'POST', {
        content_type: chosen.type,
        data,
      })
      setPhoto(updated.photo_url)
      photoDone(t('profile.photoSaved'))
    } catch (err) {
      photoFail(issue(err))
    } finally {
      photoPending(false)
    }
  }
  async function removePhoto() {
    photoFail('')
    photoDone('')
    photoPending(true)
    try {
      const updated = await api<S['Business']>('/admin/business/photo', 'DELETE')
      setPhoto(updated.photo_url)
      photoDone(t('profile.photoRemoved'))
    } catch (err) {
      photoFail(issue(err))
    } finally {
      photoPending(false)
    }
  }
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    pending(true)
    fail('')
    done('')
    try {
      await api('/admin/business', 'PUT', {
        mode,
        name: form.get('name'),
        address: form.get('address'),
        description: form.get('description'),
        phone: form.get('phone'),
        instagram: form.get('instagram'),
        telegram: form.get('telegram'),
        whatsapp: form.get('whatsapp'),
        website: form.get('website'),
      })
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
    <form className="stack admin-form" onSubmit={save}>
      <section className="card form-section stack">
        <div className="section-head">
          <span className="section-icon" aria-hidden="true">
            <Camera size={19} />
          </span>
          <h3>{t('company.profile')}</h3>
        </div>
        <div className="profile-edit-grid">
          <div className="photo-editor">
            <div className="photo-preview">
              {photo ? (
                <img src={apiBase + photo} alt={t('company.photo')} width={96} height={96} />
              ) : (
                <div className="photo-empty" aria-hidden>
                  {(b.name[0] || '').toUpperCase()}
                </div>
              )}
              <div className="stack photo-actions">
                <div className="row">
                  <button
                    type="button"
                    className="soft"
                    disabled={photoBusy}
                    onClick={() => file.current?.click()}
                  >
                    {photoBusy ? t('common.loading') : t('profile.photoChoose')}
                  </button>
                  {photo && (
                    <button
                      type="button"
                      className="link danger"
                      disabled={photoBusy}
                      onClick={removePhoto}
                    >
                      {t('profile.photoRemove')}
                    </button>
                  )}
                </div>
                <small>{t('profile.photoHint')}</small>
              </div>
              <input
                ref={file}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                hidden
                onChange={uploadPhoto}
                aria-label={t('profile.photoChoose')}
              />
            </div>
            <ErrorBox error={photoError} />
            <span role="status">{photoMessage}</span>
          </div>
          <div className="stack">
            <label>
              {t('setup.businessName')}
              <input required maxLength={160} defaultValue={b.name} name="name" autoComplete="organization" />
            </label>
            <label>
              {t('profile.description')}
              <textarea
                name="description"
                rows={5}
                maxLength={2000}
                defaultValue={b.description || ''}
                placeholder={t('profile.descriptionPlaceholder')}
              />
            </label>
          </div>
        </div>
      </section>
      <section className="card form-section stack">
        <div className="section-head">
          <span className="section-icon" aria-hidden="true">
            <Phone size={19} />
          </span>
          <h3>{t('profile.contacts')}</h3>
        </div>
        <label>
          {t('profile.phone')}
          <input
            name="phone"
            type="tel"
            autoComplete="tel"
            inputMode="tel"
            maxLength={40}
            defaultValue={b.phone || ''}
            placeholder={t('profile.phonePlaceholder')}
          />
        </label>
        <div className="fields profile-links">
          {(['instagram', 'telegram', 'whatsapp', 'website'] as const).map((name) => (
            <label key={name}>
              {t(('profile.' + name) as Key)}
              <input
                name={name}
                type="url"
                inputMode="url"
                autoComplete="url"
                maxLength={300}
                defaultValue={b[name] || ''}
                placeholder={t('profile.linkPlaceholder')}
              />
            </label>
          ))}
        </div>
      </section>
      <section className="card form-section stack">
        <div className="section-head">
          <span className="section-icon" aria-hidden="true">
            <MapPin size={19} />
          </span>
          <h3>{t('setup.where')}</h3>
        </div>
        <Mode mode={mode} set={setMode} address={b.address} />
      </section>
      <section className="card form-section stack">
        <div className="section-head">
          <span className="section-icon" aria-hidden="true">
            <Clock size={19} />
          </span>
          <h3>{t('setup.hours')}</h3>
        </div>
        <Schedule value={shifts} change={set} />
      </section>
      <div className="card form-submit-bar stack">
        <ErrorBox error={error} />
        <div className="row form-actions">
          <button disabled={busy}>{t('admin.saveSettings')}</button>
          <span role="status">{message}</span>
        </div>
      </div>
    </form>
  )
}
type Page = 'calendar' | 'bookings' | 'clients' | 'services' | 'team' | 'payment' | 'business'
const setupPages: Page[] = ['business', 'services', 'team']
const tabs: Page[] = ['calendar', 'bookings', 'clients', 'services', 'team', 'payment', 'business']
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
    <div className="stack admin-shell">
      <DiscoverySettings />
      {b.published ? (
        <>
          <div>
            <Breadcrumb items={[{ label: t('nav.catalog'), href: '/' }, { label: b.name }]} />
            <PageHeader
              title={b.name}
              icon={
                <ProfileIcon
                  name={b.name}
                  src={b.photo_url ? apiBase + b.photo_url : null}
                  kind="business"
                  size="md"
                />
              }
              actions={
                <>
                  <button onClick={share}>
                    <Copy size={16} />
                    {copied ? t('admin.copied') : t('admin.copyLink')}
                  </button>
                  <a className="link" target="_blank" rel="noreferrer" href={path}>
                    {t('admin.open')} <ExternalLink size={15} />
                  </a>
                </>
              }
            />
          </div>
          <nav className="admin-tabs">
            {tabs.map((n) => {
              const Icon =
                n === 'calendar'
                  ? Calendar
                  : n === 'bookings'
                    ? ClipboardList
                    : n === 'clients'
                      ? Users
                      : n === 'services'
                        ? Scissors
                        : n === 'team'
                          ? UsersRound
                          : n === 'payment'
                            ? CreditCard
                            : Settings
              return (
                <button key={n} type="button" aria-pressed={n === tab} onClick={() => select(n)}>
                  <Icon size={16} />
                  {t(('page.' + n) as Key)}
                </button>
              )
            })}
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
      {page === 'clients' && <Clients />}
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
    </div>
  )
}
