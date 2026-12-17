import { useState } from 'react'
import {
  BellRing,
  CalendarDays,
  CalendarX,
  Clock,
  History,
  MapPin,
  RefreshCw,
  Wallet,
} from 'lucide-react'
import { api, issue, time, money, dateText, useData, type Booking, type S } from '../../api'
import { Empty, Pill, Wait, ErrorBox, Breadcrumb, PageHeader, ProfileIcon } from '../../components/Common'
import { useI18n } from '../../i18n'

type EarlyOffer = {
  id: string
  booking_id: string
  service_name: string
  new_start_at: string
  new_end_at: string
  expires_at: string
}
type EarlyState = { watching: string[]; offers: EarlyOffer[] }

export function CustomerPage() {
  const { t } = useI18n()
  const state = useData<Booking[]>('/bookings/mine')
  const history = useData<S['ClientHistoryItem'][]>('/history/bookings')
  const early = useData<EarlyState>('/early-slot')
  const [error, fail] = useState(''),
    [busy, set] = useState(false),
    [paying, payPending] = useState('')
  async function cancel(b: Booking) {
    set(true)
    fail('')
    try {
      await api('/bookings/' + b.id + '/cancel', 'POST', undefined, crypto.randomUUID())
    } catch (e) {
      fail(issue(e))
    } finally {
      state.reload()
      set(false)
    }
  }
  async function toggleEarly(b: Booking, watching: boolean) {
    set(true)
    fail('')
    try {
      await api('/bookings/' + b.id + '/early-slot', watching ? 'DELETE' : 'PUT')
      early.reload()
    } catch (e) {
      fail(issue(e))
    } finally {
      set(false)
    }
  }
  async function acceptOffer(offer: EarlyOffer) {
    set(true)
    fail('')
    try {
      await api('/early-slot/offers/' + offer.id + '/accept', 'POST')
      state.reload()
      early.reload()
    } catch (e) {
      fail(issue(e))
      early.reload()
    } finally {
      set(false)
    }
  }
  async function declineOffer(offer: EarlyOffer) {
    set(true)
    fail('')
    try {
      await api('/early-slot/offers/' + offer.id + '/decline', 'POST')
      early.reload()
    } catch (e) {
      fail(issue(e))
    } finally {
      set(false)
    }
  }
  async function pay(b: Booking) {
    payPending(b.id)
    fail('')
    try {
      const payment = await api<{ redirect_url: string | null }>(
        '/bookings/' + b.id + '/payment',
        'POST',
      )
      if (payment.redirect_url) location.assign(payment.redirect_url)
      else fail(t('customer.noPaymentLink'))
    } catch (e) {
      fail(issue(e))
      state.reload()
    } finally {
      payPending('')
    }
  }
  const isPast = (b: Booking) =>
    b.status === 'completed' || b.status === 'cancelled' || new Date(b.start_at) < new Date()
  const current = state.data?.filter((b) => !isPast(b)) || []
  return (
    <div className="stack customer-page">
      <Breadcrumb items={[{ label: t('nav.catalog'), href: '/' }, { label: t('customer.title') }]} />
      <PageHeader
        title={t('customer.title')}
        actions={
          <button
            className="soft"
            onClick={() => {
              state.reload()
              history.reload()
            }}
          >
            <RefreshCw size={16} />
            {t('common.refresh')}
          </button>
        }
      />
      <ErrorBox error={error} />
      {!state.data ? (
        <Wait state={state} />
      ) : !current.length ? (
        <Empty icon={<CalendarX />}>{t('customer.empty')}</Empty>
      ) : (
        <div className="booking-list">
          {current.map((b) => {
            const active =
              (b.status === 'requested' || b.status === 'confirmed') &&
              new Date(b.start_at) > new Date()
            const watching = !!early.data?.watching.includes(b.id)
            const offer = early.data?.offers.find((o) => o.booking_id === b.id)
            const showPay = b.payment_status === 'pending' && b.status !== 'cancelled'
            const showEarly = active && !offer
            return (
              <article className="card booking-card" key={b.id}>
                <div className="booking-card-head">
                  <div className="booking-date">
                    <span className="booking-date-icon" aria-hidden="true">
                      <CalendarDays size={18} />
                    </span>
                    <div>
                      <strong>{dateText(b.start_at)}</strong>
                      <span>
                        {time(b.start_at)}–{time(b.end_at)} ·{' '}
                        {t('common.min', { n: b.duration_minutes })}
                      </span>
                    </div>
                  </div>
                  <Pill status={b.status} />
                </div>
                <div className="booking-card-main">
                  <div className="spread booking-card-title">
                    <h3>{b.service_name}</h3>
                    <strong className="price">{money(b.total_price_kzt)}</strong>
                  </div>
                  {b.addons.length > 0 && (
                    <p className="booking-addons">{b.addons.map((x) => x.name).join(' · ')}</p>
                  )}
                  <p className="meta-line">
                    <Clock size={15} aria-hidden="true" />
                    {t('common.min', { n: b.duration_minutes })}
                  </p>
                  <p className="meta-line">
                    <MapPin size={15} aria-hidden="true" />
                    {b.service_address}
                  </p>
                </div>
                {b.payment_required_kzt > 0 && (
                  <div
                    className={
                      'notice payment-notice' + (b.payment_status === 'paid' ? ' ok' : '')
                    }
                  >
                    <Wallet size={16} aria-hidden="true" />
                    <span>
                      {b.payment_status === 'paid'
                        ? t('customer.paid') +
                          (b.paid_at ? ' ' + dateText(b.paid_at) + ', ' + time(b.paid_at) : '')
                        : b.payment_status === 'pending'
                          ? b.payment_expires_at
                            ? t('customer.pendingUntil', {
                                amount: money(b.payment_required_kzt),
                                time: time(b.payment_expires_at),
                              })
                            : t('customer.pending', { amount: money(b.payment_required_kzt) })
                          : b.payment_status === 'expired'
                            ? t('customer.expired')
                            : b.payment_status === 'failed'
                              ? t('customer.failed')
                              : ''}
                    </span>
                  </div>
                )}
                {offer && (
                  <div className="offer-panel stack">
                    <strong className="offer-title">
                      <BellRing size={16} aria-hidden="true" />
                      <span>
                        {t('customer.earlierOffer', {
                          when:
                            dateText(offer.new_start_at) +
                            ' · ' +
                            time(offer.new_start_at) +
                            '–' +
                            time(offer.new_end_at),
                        })}
                      </span>
                    </strong>
                    <div className="row">
                      <button disabled={busy} onClick={() => acceptOffer(offer)}>
                        {t('customer.moveHere')}
                      </button>
                      <button
                        disabled={busy}
                        className="link"
                        onClick={() => declineOffer(offer)}
                      >
                        {t('customer.declineEarlier')}
                      </button>
                    </div>
                  </div>
                )}
                {(showPay || showEarly || b.can_cancel) && (
                  <div className="booking-card-actions">
                    {showPay && (
                      <button disabled={paying === b.id} onClick={() => pay(b)}>
                        {paying === b.id
                          ? t('customer.payOpening')
                          : t('customer.pay', { amount: money(b.payment_required_kzt) })}
                      </button>
                    )}
                    {showEarly && (
                      <button
                        disabled={busy}
                        className="soft"
                        onClick={() => toggleEarly(b, watching)}
                      >
                        {watching ? t('customer.wantingEarlier') : t('customer.wantEarlier')}
                      </button>
                    )}
                    {b.can_cancel && (
                      <button disabled={busy} className="link danger" onClick={() => cancel(b)}>
                        {t('customer.cancelBooking')}
                      </button>
                    )}
                  </div>
                )}
              </article>
            )
          })}
        </div>
      )}
      <section className="stack history-section">
        <div className="section-title-row">
          <span className="section-icon" aria-hidden="true">
            <History size={19} />
          </span>
          <h2>{t('history.title')}</h2>
        </div>
        {!history.data ? (
          <Wait state={history} />
        ) : !history.data.length ? (
          <p className="hint">{t('history.empty')}</p>
        ) : (
          <div className="history-grid">
            {history.data.map((h) => (
              <article className="card history-card" key={h.id}>
                <div className="spread">
                  <h3>
                    {h.service_name} · {money(h.total_price_kzt)}
                  </h3>
                  <Pill status={h.status} />
                </div>
                <p className="entity-line">
                  <ProfileIcon name={h.business_name} kind="business" size="xs" />
                  {h.business_name}
                </p>
                <strong>
                  {dateText(h.start_at)} · {time(h.start_at)}–{time(h.end_at)}
                </strong>
                {h.payment_status === 'paid' && (
                  <p>
                    {t('customer.paid')}
                    {h.paid_at ? ' ' + dateText(h.paid_at) + ', ' + time(h.paid_at) : ''}
                  </p>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
