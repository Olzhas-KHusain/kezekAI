import { useState } from 'react'
import { Users } from 'lucide-react'
import { api, dateText, issue, money, time, useData, type S } from '../../api'
import { Empty, ErrorBox, Pill, Wait } from '../../components/Common'
import { useI18n } from '../../i18n'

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
    <div className="stack">
      <p className="hint">{t('admin.clientsHint')}</p>
      <ErrorBox error={error} />
      {!state.data ? (
        <Wait state={state} />
      ) : !state.data.length ? (
        <Empty icon={<Users />}>{t('admin.noClients')}</Empty>
      ) : (
        state.data.map((c) => (
          <article className="card stack" key={c.user_id}>
            <div className="spread">
              <h3>{c.name}</h3>
              <span className="row">
                <a className="link" href={'/client/' + c.user_id}>
                  {t('clientProfile.viewProfile')}
                </a>
                <a className="link" href={'/chat?user=' + c.user_id}>
                  {t('admin.openChat')}
                </a>
              </span>
            </div>
            <p>{c.email}</p>
            <div className="fields">
              <span>
                {t('admin.visits')}: {c.visits_total}
              </span>
              <span>
                {t('admin.completed')}: {c.visits_completed}
              </span>
              <span>
                {t('admin.cancelled')}: {c.visits_cancelled}
              </span>
              <span>
                {t('admin.totalSpent')}: {money(c.total_spent_kzt)}
              </span>
              <span>
                {t('admin.lastVisit')}:{' '}
                {c.last_visit_at
                  ? dateText(c.last_visit_at) + ', ' + time(c.last_visit_at)
                  : '—'}
              </span>
              <span>
                {t('admin.nextVisit')}:{' '}
                {c.next_visit_at
                  ? dateText(c.next_visit_at) + ', ' + time(c.next_visit_at)
                  : '—'}
              </span>
            </div>
            <div>
              <button
                className="link"
                disabled={busy === c.user_id}
                aria-expanded={openId === c.user_id}
                aria-busy={busy === c.user_id}
                onClick={() => toggle(c)}
              >
                {openId === c.user_id ? t('admin.hideHistory') : t('admin.showHistory')}
              </button>
            </div>
            {openId === c.user_id && (
              <div className="stack">
                {history === null ? (
                  <p role="status">{t('common.loading')}</p>
                ) : !history.length ? (
                  <p className="hint">{t('admin.noHistory')}</p>
                ) : (
                  history.map((b) => (
                    <div className="spread" key={b.id}>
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
        ))
      )}
    </div>
  )
}
