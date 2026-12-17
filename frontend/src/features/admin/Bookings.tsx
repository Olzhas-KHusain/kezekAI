import { useState } from 'react'
import { api, issue, localDay, shift, format, dateText, time, money, useData, type S } from '../../api'
import { Empty, Pill, Wait, ErrorBox, ProfileIcon } from '../../components/Common'
import { ChevronLeft, ChevronRight, RefreshCw, CalendarDays, MapPin, Wallet } from 'lucide-react'
import { useI18n } from '../../i18n'
type Row = S['AdminBooking']
type Props = { team: S['TeamMember'][] }
function Record({ row: b, team, refresh }: Props & { row: Row; refresh: () => void }) {
  const { t } = useI18n()
  const path = '/admin/bookings/' + b.id
  const [open, set] = useState(false),
    [id, pick] = useState(''),
    [error, fail] = useState(''),
    [busy, pending] = useState(false)
  const state = useData<S['Candidate'][]>(open ? path + '/candidates' : null)
  const assigned = b.job_status === 'assigned',
    chosen = id || b.employee_user_id,
    unpaid = b.payment_required_kzt > 0 && b.payment_status !== 'paid'
  async function action(kind: string) {
    pending(true)
    fail('')
    try {
      await api(
        path + '/' + kind,
        'POST',
        kind === 'cancel' ? undefined : { employee_user_id: chosen },
        crypto.randomUUID(),
      )
      set(false)
      pick('')
      refresh()
    } catch (e) {
      fail(issue(e))
      state.reload()
      refresh()
    } finally {
      pending(false)
    }
  }
  return (
    <article className="card booking-admin-card">
      <div className="booking-admin-top">
        <div className="stamp booking-stamp">
          <strong>{time(b.start_at)}</strong>
          <small>{dateText(b.start_at)}</small>
        </div>
        <div className="stack booking-admin-info">
          <div className="spread">
            <h3>
              {b.service_name} · {money(b.total_price_kzt)}
            </h3>
            <Pill status={b.job_status === 'in_progress' ? 'in_progress' : b.status} />
          </div>
          <div className="booking-admin-meta">
            <span className="entity-line">
              <ProfileIcon name={b.customer_name} kind="person" size="xs" />
              {b.customer_name}
            </span>
            <span>
              · {t('common.min', { n: b.duration_minutes })}{' '}
              {b.addons.map((x) => ' + ' + x.name).join('')}
            </span>
          </div>
          <p className="meta-line">
            <MapPin size={15} aria-hidden="true" />
            {b.service_address}
          </p>
          {b.payment_required_kzt > 0 && (
            <p className={'notice payment-notice' + (b.payment_status === 'paid' ? ' ok' : '')}>
              <Wallet size={15} aria-hidden="true" />
              <span>
                {b.payment_status === 'paid'
                  ? t('bookings.paid', { amount: money(b.payment_required_kzt) })
                  : b.payment_status === 'pending'
                    ? b.payment_expires_at
                      ? t('bookings.pendingUntil', {
                          amount: money(b.payment_required_kzt),
                          time: time(b.payment_expires_at),
                        })
                      : t('bookings.pending', { amount: money(b.payment_required_kzt) })
                    : t('bookings.unpaid')}
              </span>
            </p>
          )}
          <small className="booking-performer">
            <ProfileIcon
              name={team.find((m) => m.id === b.employee_user_id)?.name}
              kind="person"
              size="xs"
            />
            {t('bookings.performer', {
              name: team.find((m) => m.id === b.employee_user_id)?.name || '',
            })}
          </small>
        </div>
      </div>
      {(b.status === 'requested' || assigned) && (
        <div className="booking-admin-actions">
          {!unpaid && (
            <button className="soft" aria-expanded={open} onClick={() => set(!open)}>
              {open
                ? t('bookings.collapse')
                : assigned
                  ? t('bookings.changePerformer')
                  : t('bookings.choosePerformer')}
            </button>
          )}
          <button disabled={busy} className="link danger" onClick={() => action('cancel')}>
            {t('bookings.cancelBooking')}
          </button>
        </div>
      )}
      {open &&
        (state.data ? (
          state.data.length ? (
            <div className="assign-panel row">
              <label>
                {t('bookings.performerLabel')}
                <select value={chosen} onChange={(e) => pick(e.target.value)}>
                  {!state.data.some((x) => x.employee_user_id === chosen) && (
                    <option value={chosen} disabled>
                      {t('bookings.chooseEmployee')}
                    </option>
                  )}
                  {state.data.map((m) => (
                    <option key={m.employee_user_id} value={m.employee_user_id}>
                      {m.name}
                    </option>
                  ))}
                </select>
              </label>
              <button
                disabled={
                  busy ||
                  !state.data.some((x) => x.employee_user_id === chosen) ||
                  (assigned && chosen === b.employee_user_id)
                }
                onClick={() => action(assigned ? 'reassign' : 'confirm')}
              >
                {assigned ? t('bookings.reassign') : t('bookings.confirm')}
              </button>
            </div>
          ) : (
            <Empty icon={<CalendarDays />}>{t('bookings.noEmployees')}</Empty>
          )
        ) : (
          <Wait state={state} />
        ))}
      <ErrorBox error={error} />
    </article>
  )
}
export function Bookings({ team, calendar }: Props & { calendar: boolean }) {
  const { t } = useI18n()
  const [day, set] = useState(localDay()),
    state = useData<Row[]>('/admin/bookings')
  if (!state.data) return <Wait state={state} />
  const rows = state.data.filter((b) => !calendar || localDay(new Date(b.start_at)) === day)
  const start = shift(day, -((new Date(day).getUTCDay() + 6) % 7))
  return (
    <section className="stack admin-section">
      <div className="spread bookings-head">
        <h2>{calendar ? dateText(day) : t('bookings.all')}</h2>
        <div className="row bookings-controls">
          {calendar && (
            <>
              <button
                className="soft"
                aria-label={t('bookings.prevWeek')}
                onClick={() => set(shift(day, -7))}
              >
                <ChevronLeft />
              </button>
              <button className="soft" onClick={() => set(localDay())}>
                {t('common.today')}
              </button>
              <button
                className="soft"
                aria-label={t('bookings.nextWeek')}
                onClick={() => set(shift(day, 7))}
              >
                <ChevronRight />
              </button>
            </>
          )}
          <button className="soft" onClick={state.reload}>
            <RefreshCw size={16} />
            {t('common.refresh')}
          </button>
        </div>
      </div>
      {calendar && (
        <div className="week">
          {Array.from({ length: 7 }, (_, i) => shift(start, i)).map((d) => (
            <button key={d} aria-pressed={d === day} onClick={() => set(d)}>
              <small>{format(d, { weekday: 'short' })}</small>
              {Number(d.slice(-2))}
              <i>
                {state.data?.some(
                  (b) => b.status !== 'cancelled' && localDay(new Date(b.start_at)) === d,
                )
                  ? '•'
                  : ''}
              </i>
            </button>
          ))}
        </div>
      )}
      {!rows.length && <Empty icon={<CalendarDays />}>{calendar ? t('bookings.emptyDay') : t('bookings.emptyAll')}</Empty>}
      {rows.length > 0 && (
        <div className="booking-admin-list">
          {rows.map((row) => (
            <Record row={row} key={row.id} team={team} refresh={state.reload} />
          ))}
        </div>
      )}
    </section>
  )
}
