import { startBooking } from '../../analytics'
import { useState } from 'react'
import { ArrowRight, Check, MapPin, Clock, CalendarDays, Scissors, Plus } from 'lucide-react'
import {
  api,
  apiBase,
  issue,
  useData,
  time,
  money,
  localDay,
  dateText,
  RequestError,
  type S,
  type User,
} from '../../api'
import { Steps, Empty, Wait, ErrorBox, Pill, Breadcrumb, ProfileIcon } from '../../components/Common'
import { AuthForm } from '../auth/AuthForm'
import { useI18n } from '../../i18n'

export function PublicBooking({
  slug,
  user,
  done,
}: {
  slug: string
  user: User | null
  done: (u: User) => void
}) {
  const { t } = useI18n()
  const base = '/public/businesses/' + encodeURIComponent(slug)
  const profile = useData<S['PublicBusiness']>(base)
  const b = profile.data
  const [step, go] = useState(0),
    [id, pick] = useState(new URLSearchParams(location.search).get('service') || ''),
    [extras, set] = useState<string[]>([]),
    [day, date] = useState(localDay()),
    [slot, choose] = useState(''),
    [address, write] = useState('')
  const [busy, pending] = useState(false),
    [error, fail] = useState(''),
    [key, reset] = useState(crypto.randomUUID()),
    [paying, setPaying] = useState(false),
    [result, saved] = useState<S['Booking']>()
  const service = b?.services.find((s) => s.id === id)
  const params = new URLSearchParams({ service_id: id, day })
  extras.forEach((x) => params.append('addon_ids', x))
  const state = useData<S['AvailabilityResult']>(id ? base + '/availability?' + params : null)
  const q = state.data
  function clear() {
    choose('')
    fail('')
    reset(crypto.randomUUID())
  }
  async function submit() {
    if (!b || !q || !slot || busy) return
    const data: S['CreateBookingInput'] = {
      service_id: id,
      addon_ids: extras,
      starts_at: slot,
      quote_version: q.quote_version,
      business_slug: slug,
      ...(b.mode === 'at_customer' ? { customer_address: address.trim() } : {}),
    }
    pending(true)
    fail('')
    try {
      saved(await api<S['Booking']>('/bookings', 'POST', data, key))
    } catch (e) {
      if (e instanceof RequestError && [404, 409, 422].includes(e.status)) {
        pick('')
        set([])
        clear()
        profile.reload()
        go(0)
      }
      if (e instanceof RequestError && e.status === 401) location.reload()
      fail(issue(e))
    } finally {
      pending(false)
    }
  }
  async function pay() {
    if (!result || paying) return
    setPaying(true)
    fail('')
    try {
      const payment = await api<S['PaymentInit']>(
        '/bookings/' + result.id + '/payment',
        'POST',
      )
      if (payment.redirect_url) location.assign(payment.redirect_url)
      else fail(t('booking.noProviderLink'))
    } catch (e) {
      fail(issue(e))
    } finally {
      setPaying(false)
    }
  }
  if (!b) return <Wait state={profile} />
  const travel = b.mode === 'at_customer'
  const canBook = user?.role === 'customer' || (user?.role === 'admin' && user.business_id === b.id)
  if (result)
    return (
      <div className="narrow card stack success">
        <Check size={40} />
        <h1>{t('booking.sent')}</h1>
        <Pill status={result.status} />
        <h3>
          {result.service_name} · {money(result.total_price_kzt)}
        </h3>
        <p>
          {dateText(result.start_at)}, {time(result.start_at)}–{time(result.end_at)} ·{' '}
          {result.service_address}
        </p>
        {result.payment_status === 'pending' && result.payment_required_kzt > 0 ? (
          <>
            <p>
              {t('booking.payNeeded', { amount: money(result.payment_required_kzt) })}{' '}
              {result.payment_expires_at &&
                t('booking.payBefore', { time: time(result.payment_expires_at) })}
            </p>
            <button disabled={paying} onClick={pay}>
              {paying
                ? t('customer.payOpening')
                : t('customer.pay', { amount: money(result.payment_required_kzt) })}
            </button>
          </>
        ) : result.payment_status === 'paid' ? (
          <p>{t('booking.paidNote')}</p>
        ) : null}
        <ErrorBox error={error} />
        <a className="link" href="/my-bookings">
          {t('nav.myBookings')}
        </a>
      </div>
    )
  const next = step === 0 ? !!service : step === 1 ? !!q : !!slot
  return (
    <>
      <Breadcrumb items={[{ label: t('nav.catalog'), href: '/' }, { label: b.name, href: '/company/' + slug }, { label: t('company.book') }]} />
      <div className="profile">
        <div className="entity-heading">
          <ProfileIcon
            name={b.name}
            src={b.photo_url ? apiBase + b.photo_url : null}
            kind="business"
            size="md"
          />
          <h1>{b.name}</h1>
        </div>
        <div className="row">
          <MapPin size={17} />
          {travel ? (
            t('booking.travel')
          ) : (
            <a
              target="_blank"
              rel="noreferrer"
              href={
                'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(b.address || '')
              }
            >
              {b.address}
            </a>
          )}
          <span>{t('booking.almatyTime')}</span>
          <a href={'/company/' + slug}>{t('company.about')}</a>
        </div>
      </div>
      <Steps
        step={step}
        labels={[
          t('booking.stepService'),
          t('booking.stepAddons'),
          t('booking.stepTime'),
          t('booking.stepConfirm'),
        ]}
      />
      <div className="checkout">
        <div className="stack">
          <h2>
            {
              [
                t('booking.titleService'),
                t('booking.titleAddons'),
                t('booking.titleTime'),
                t('booking.titleReview'),
              ][step]
            }
          </h2>
          {step === 0 &&
            (!b.services.length ? (
              <Empty icon={<Scissors />}>{t('booking.noServices')}</Empty>
            ) : (
              b.services.map((s) => (
                <button
                  key={s.id}
                  className="choice"
                  aria-pressed={s.id === id}
                  onClick={() => {
                    startBooking()
                    pick(s.id)
                    set([])
                    clear()
                  }}
                >
                  <div>
                    <strong>{s.name}</strong>
                    {s.description && <p>{s.description}</p>}
                    <small>
                      <Clock size={14} />
                      {t('common.min', { n: s.duration_minutes })}
                    </small>
                    {s.payment_mode === 'full' && <small>{t('booking.onlinePay')}</small>}
                    {s.payment_mode === 'deposit' && (
                      <small>{t('services.depositAmount', { amount: money(s.deposit_kzt || 0) })}</small>
                    )}
                  </div>
                  <b>{money(s.price_kzt)}</b>
                  <i>{s.id === id && <Check size={15} />}</i>
                </button>
              ))
            ))}
          {step === 1 &&
            (service?.addons.length ? (
              <>
                <p>{t('booking.addonsHint')}</p>
                {service.addons.map((a) => (
                  <button
                    key={a.id}
                    className="choice"
                    aria-pressed={extras.includes(a.id)}
                    onClick={() => {
                      clear()
                      startBooking()
                      set(extras.includes(a.id) ? extras.filter((x) => x !== a.id) : [...extras, a.id])
                    }}
                  >
                    <div>
                      <strong>{a.name}</strong>
                      <small>
                        {a.duration_minutes
                          ? t('booking.plusMin', { n: a.duration_minutes })
                          : t('booking.noTimeIncrease')}
                      </small>
                    </div>
                    <b>+{money(a.price_kzt)}</b>
                    <i>{extras.includes(a.id) && <Check size={14} />}</i>
                  </button>
                ))}
              </>
            ) : (
              <Empty icon={<Plus />}>{t('booking.noAddons')}</Empty>
            ))}
          {step === 2 && (
            <>
              <label>
                {t('booking.dateLabel')}
                <input
                  type="date"
                  value={day}
                  min={localDay()}
                  onChange={(e) => {
                    date(e.target.value)
                    clear()
                  }}
                />
              </label>
              {q &&
                (q.slots.length ? (
                  <div className="slots">
                    {q.slots.map((x) => (
                      <button
                        key={x.starts_at}
                        className="soft"
                        aria-pressed={slot === x.starts_at}
                        onClick={() => {
                          startBooking()
                          choose(x.starts_at)
                          reset(crypto.randomUUID())
                        }}
                      >
                        {time(x.starts_at)}
                      </button>
                    ))}
                  </div>
                ) : (
                  <Empty icon={<Clock />}>{t('booking.noSlots')}</Empty>
                ))}
            </>
          )}
          {step === 3 && (
            <>
              <div className="card stack">
                <h3>
                  {dateText(day)}, {time(slot)}
                </h3>
                {travel ? (
                  <label>
                    {t('booking.addressLabel')}
                    <input
                      value={address}
                      onChange={(e) => {
                        write(e.target.value)
                        reset(crypto.randomUUID())
                      }}
                      required
                      maxLength={500}
                      placeholder={t('booking.addressPlaceholder')}
                    />
                  </label>
                ) : (
                  <p>{b.address}</p>
                )}
                <p>{t('booking.adminConfirms')}</p>
              </div>
              {!user ? (
                <div className="card">
                  <AuthForm compact done={done} />
                </div>
              ) : !canBook ? (
                <p>{t('booking.logoutHint')}</p>
              ) : (
                <p>{t('booking.customer', { name: user.name })}</p>
              )}
            </>
          )}
        </div>
        <aside className="summary stack">
          <CalendarDays size={26} />
          <h3>{t('booking.summary')}</h3>
          {id && !q ? (
            <Wait state={state} />
          ) : q ? (
            <>
              <div className="spread">
                <span>{q.service_name}</span>
                <b>{money(q.base_price_kzt)}</b>
              </div>
              {q.addons.map((a) => (
                <div className="spread" key={a.addon_id}>
                  <span>{a.name}</span>
                  <b>{money(a.price_kzt)}</b>
                </div>
              ))}
              <hr />
              <div className="spread">
                <strong>{t('booking.total')}</strong>
                <h3>{money(q.total_price_kzt)}</h3>
              </div>
              <p>
                {t('common.min', { n: q.duration_minutes })}{' '}
                {slot &&
                  ' · ' +
                    dateText(day) +
                    ', ' +
                    time(slot) +
                    '–' +
                    time(new Date(Date.parse(slot) + q.duration_minutes * 60000).toISOString())}
              </p>
            </>
          ) : (
            <p>{t('booking.chooseServiceHint')}</p>
          )}
          {service && service.payment_mode !== 'none' && (
            <p>
              {t('booking.paymentNote', {
                amount:
                  service.payment_mode === 'deposit'
                    ? money(service.deposit_kzt || 0)
                    : money(q?.total_price_kzt || service.price_kzt),
              })}
            </p>
          )}
          <ErrorBox error={error} />
          {step < 3 ? (
            <button disabled={!next} onClick={() => go(step + 1)}>
              {t('booking.continue')} <ArrowRight size={16} />
            </button>
          ) : (
            canBook && (
              <button disabled={busy || (travel && !address.trim())} onClick={submit}>
                {busy ? t('booking.sending') : t('booking.submit')}
              </button>
            )
          )}
          {step > 0 && (
            <button
              className="link"
              disabled={busy}
              onClick={() => {
                go(step - 1)
                fail('')
              }}
            >
              {t('common.back')}
            </button>
          )}
        </aside>
      </div>
    </>
  )
}
