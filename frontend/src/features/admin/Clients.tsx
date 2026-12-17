import { useState } from 'react'
import { ChevronDown, MessageCircle, UserRound, Users } from 'lucide-react'
import { api, dateText, issue, money, time, useData, type S } from '../../api'
import { Empty, ErrorBox, Pill, Wait } from '../../components/Common'
import { useI18n } from '../../i18n'

function initials(name: string) {
  return (
    name
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((word) => word[0]?.toUpperCase() || '')
      .join('') || '?'
  )
}

export function Clients() {
  const { t } = useI18n()
  const state = useData<S['AdminClient'][]>('/admin/clients')
  const [openId, setOpenId] = useState('')
  const [history, setHistory] = useState<S['Booking'][] | null>(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')

  async function toggle(client: S['AdminClient']) {
    if (openId === client.user_id) {
      setOpenId('')
      setHistory(null)
      return
    }
    setOpenId(client.user_id)
    setHistory(null)
    setBusy(client.user_id)
    setError('')
    try {
      setHistory(
        await api<S['Booking'][]>('/admin/clients/' + client.user_id + '/bookings'),
      )
    } catch (e) {
      setError(issue(e))
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="stack admin-section">
      <p className="hint">{t('admin.clientsHint')}</p>
      <ErrorBox error={error} />
      {!state.data ? (
        <Wait state={state} />
      ) : !state.data.length ? (
        <Empty icon={<Users />}>{t('admin.noClients')}</Empty>
      ) : (
        <div className="client-grid">
          {state.data.map((c) => {
            const open = openId === c.user_id
            return (
              <article className={'card client-card' + (open ? ' open' : '')} key={c.user_id}>
                <div className="client-card-head">
                  <span className="avatar" aria-hidden="true">
                    {initials(c.name)}
                  </span>
                  <div className="client-identity">
                    <h3>{c.name}</h3>
                    <p>{c.email}</p>
                  </div>
                  <span className="row client-links">
                    <a className="chip-link" href={'/client/' + c.user_id}>
                      <UserRound size={15} aria-hidden="true" />
                      {t('clientProfile.viewProfile')}
                    </a>
                    <a className="chip-link" href={'/chat?user=' + c.user_id}>
                      <MessageCircle size={15} aria-hidden="true" />
                      {t('admin.openChat')}
                    </a>
                  </span>
                </div>
                <dl className="stat-grid">
                  <div>
                    <dt>{t('admin.visits')}</dt>
                    <dd>{c.visits_total}</dd>
                  </div>
                  <div>
                    <dt>{t('admin.completed')}</dt>
                    <dd>{c.visits_completed}</dd>
                  </div>
                  <div>
                    <dt>{t('admin.cancelled')}</dt>
                    <dd>{c.visits_cancelled}</dd>
                  </div>
                  <div>
                    <dt>{t('admin.totalSpent')}</dt>
                    <dd>{money(c.total_spent_kzt)}</dd>
                  </div>
                  <div className="wide">
                    <dt>{t('admin.lastVisit')}</dt>
                    <dd>
                      {c.last_visit_at
                        ? dateText(c.last_visit_at) + ', ' + time(c.last_visit_at)
                        : '—'}
                    </dd>
                  </div>
                  <div className="wide">
                    <dt>{t('admin.nextVisit')}</dt>
                    <dd>
                      {c.next_visit_at
                        ? dateText(c.next_visit_at) + ', ' + time(c.next_visit_at)
                        : '—'}
                    </dd>
                  </div>
                </dl>
                <div className="client-history-toggle">
                  <button
                    className="link"
                    disabled={busy === c.user_id}
                    aria-expanded={open}
                    aria-busy={busy === c.user_id}
                    onClick={() => toggle(c)}
                  >
                    <ChevronDown
                      size={16}
                      className={'history-chevron' + (open ? ' rotated' : '')}
                      aria-hidden="true"
                    />
                    {open ? t('admin.hideHistory') : t('admin.showHistory')}
                  </button>
                </div>
                {open && (
                  <div className="history-panel stack">
                    {history === null ? (
                      <p role="status">{t('common.loading')}</p>
                    ) : !history.length ? (
                      <p className="hint">{t('admin.noHistory')}</p>
                    ) : (
                      history.map((b) => (
                        <div className="history-row spread" key={b.id}>
                          <span>
                            {dateText(b.start_at)} · {time(b.start_at)} · {b.service_name} ·{' '}
                            {money(b.total_price_kzt)}
                          </span>
                          <Pill status={b.status} />
                        </div>
                      ))
                    )}
                  </div>
                )}
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
