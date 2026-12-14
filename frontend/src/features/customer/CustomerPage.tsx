import { useState } from 'react'
import { RefreshCw } from 'lucide-react'
import { api, issue, time, money, dateText, useData, type Booking } from '../../api'
import { Empty, Pill, Wait, ErrorBox } from '../../components/Common'
export function CustomerPage() {
  const state = useData<Booking[]>('/bookings/mine')
  const [error, fail] = useState(''),
    [busy, set] = useState(false)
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
  return (
    <div className="stack">
      <div className="spread">
        <h1>Мои записи</h1>
        <button className="link" onClick={state.reload}>
          <RefreshCw size={16} />
          Обновить
        </button>
      </div>
      <ErrorBox error={error} />
      {!state.data ? (
        <Wait state={state} />
      ) : !state.data.length ? (
        <Empty>Откройте ссылку заведения, чтобы выбрать услугу и время</Empty>
      ) : (
        state.data.map((b) => (
          <article className="card stack" key={b.id}>
            <div className="spread">
              <h3>
                {b.service_name} · {money(b.total_price_kzt)}
              </h3>
              <Pill status={b.status} />
            </div>
            {b.addons.length > 0 && <p>{b.addons.map((x) => x.name).join(' · ')}</p>}
            <strong>
              {dateText(b.start_at)} · {time(b.start_at)}–{time(b.end_at)} · {b.duration_minutes} мин
            </strong>
            <p>{b.service_address}</p>
            {b.can_cancel && (
              <div>
                <button disabled={busy} className="link danger" onClick={() => cancel(b)}>
                  Отменить запись
                </button>
              </div>
            )}
          </article>
        ))
      )}
    </div>
  )
}
