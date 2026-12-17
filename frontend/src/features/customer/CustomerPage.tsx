import { useState } from 'react'
import { RefreshCw, CalendarX } from 'lucide-react'
import { api, issue, time, money, dateText, useData, type Booking, type S } from '../../api'
import { Empty, Pill, Wait, ErrorBox, Breadcrumb } from '../../components/Common'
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
    <div className="stack">
      <Breadcrumb items={[{ label: t('nav.catalog'), href: '/' }, { label: t('customer.title') }]} />
      <div className="spread">
        <h1>{t('customer.title')}</h1>
        <button
          className="link"
          onClick={() => {
            state.reload()
            history.reload()
          }}
        >
          <RefreshCw size={16} />
          {t('common.refresh')}
        </button>
      </div>
      <ErrorBox error={error} />
      {!state.data ? (
        <Wait state={state} />
      ) : !current.length ? (
        <Empty icon={<CalendarX />}>{t('customer.empty')}</Empty>
      ) : (
        current.map((b) => {
          const active =
            (b.status === 'requested' || b.status === 'confirmed') &&
            new Date(b.start_at) > new Date()
          const watching = !!early.data?.watching.includes(b.id)
          const offer = early.data?.offers.find((o) => o.booking_id === b.id)
          return (
            <article className="card stack" key={b.id}>
              <div className="spread">
                <h3>
                  {b.service_name} · {money(b.total_price_kzt)}
                </h3>
                <Pill status={b.status} />
              </div>
              {b.addons.length > 0 && <p>{b.addons.map((x) => x.name).join(' · ')}</p>}
              <strong>
                {dateText(b.start_at)} · {time(b.start_at)}–{time(b.end_at)} ·{' '}
                {t('common.min', { n: b.duration_minutes })}
              </strong>
              <p>{b.service_address}</p>
              {b.payment_required_kzt > 0 && (
                <p>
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
                </p>
              )}
              {offer && (
                <div className="stack">
                  <strong>
                    {t('customer.earlierOffer', {
                      when:
                        dateText(offer.new_start_at) +
                        ' · ' +
                        time(offer.new_start_at) +
                        '–' +
                        time(offer.new_end_at),
                    })}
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
              {b.payment_status === 'pending' && b.status !== 'cancelled' && (
                <div>
                  <button disabled={paying === b.id} onClick={() => pay(b)}>
                    {paying === b.id
                      ? t('customer.payOpening')
                      : t('customer.pay', { amount: money(b.payment_required_kzt) })}
                  </button>
                </div>
              )}
              {active && !offer && (
                <div>
                  <button
                    disabled={busy}
                    className="link"
                    onClick={() => toggleEarly(b, watching)}
                  >
                    {watching ? t('customer.wantingEarlier') : t('customer.wantEarlier')}
                  </button>
                </div>
              )}
              {b.can_cancel && (
                <div>
                  <button disabled={busy} className="link danger" onClick={() => cancel(b)}>
                    {t('customer.cancelBooking')}
                  </button>
                </div>
              )}
            </article>
          )
        })
      )}
      <h2>{t('history.title')}</h2>
      {!history.data ? (
        <Wait state={history} />
      ) : !history.data.length ? (
        <p className="hint">{t('history.empty')}</p>
      ) : (
        history.data.map((h) => (
          <article className="card stack" key={h.id}>
            <div className="spread">
              <h3>
                {h.service_name} · {money(h.total_price_kzt)}
              </h3>
              <Pill status={h.status} />
            </div>
            <p>{h.business_name}</p>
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
        ))
      )}
    </div>
  )
}
