import { useState } from 'react'
import { MapPin, RefreshCw } from 'lucide-react'
import { api, issue, time, localDay, useData, type S } from '../../api'
import { Empty, Pill, Wait, ErrorBox } from '../../components/Common'
export function EmployeePage() {
  const [day, date] = useState(localDay()),
    state = useData<S['Job'][]>('/employee/jobs?day=' + day)
  const [error, fail] = useState(''),
    [busy, set] = useState(false)
  async function advance(job: S['Job']) {
    set(true)
    fail('')
    try {
      await api(
        '/employee/jobs/' + job.id + '/status',
        'POST',
        { status: job.status === 'assigned' ? 'in_progress' : 'completed' },
        crypto.randomUUID(),
      )
    } catch (e) {
      fail(issue(e))
    } finally {
      state.reload()
      set(false)
    }
  }
  return (
    <div className="stack">
      <h1>Мои задания</h1>
      <div className="row">
        <input
          aria-label="Дата заданий"
          type="date"
          value={day}
          onChange={(e) => date(e.target.value)}
        />
        <button className="soft" onClick={() => date(localDay())}>
          Сегодня
        </button>
        <button className="link" onClick={state.reload}>
          <RefreshCw size={16} />
          Обновить
        </button>
      </div>
      <ErrorBox error={error} />
      {!state.data ? (
        <Wait state={state} />
      ) : !state.data.length ? (
        <Empty>На этот день заданий нет</Empty>
      ) : (
        state.data.map((j) => (
          <article className="card stack" key={j.id}>
            <div className="spread">
              <h3>
                {time(j.start_at)}–{time(j.end_at)} · {j.service_name}
              </h3>
              <Pill status={j.status} />
            </div>
            {j.addon_names.length > 0 && <p>{j.addon_names.join(' · ')}</p>}
            <div className="row">
              <MapPin size={17} />
              {j.service_address}
            </div>
            {['assigned', 'in_progress'].includes(j.status) && (
              <div>
                <button disabled={busy} onClick={() => advance(j)}>
                  {j.status === 'assigned' ? 'Начать работу' : 'Завершить'}
                </button>
              </div>
            )}
          </article>
        ))
      )}
    </div>
  )
}
