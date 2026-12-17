import { useState } from 'react'
import {
  CalendarDays,
  Check,
  ClipboardList,
  Clock,
  MapPin,
  Play,
  RefreshCw,
} from 'lucide-react'
import { api, issue, time, localDay, useData, type S } from '../../api'
import { Empty, Pill, Wait, ErrorBox, Breadcrumb, PageHeader } from '../../components/Common'
import { useI18n } from '../../i18n'

const statuses = ['assigned', 'in_progress', 'completed', 'cancelled'] as const

export function EmployeePage() {
  const { t } = useI18n()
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
  const counts = statuses
    .map((status) => ({
      status,
      count: state.data?.filter((job) => job.status === status).length || 0,
    }))
    .filter((item) => item.count > 0)
  return (
    <div className="stack employee-page">
      <Breadcrumb
        items={[{ label: t('nav.catalog'), href: '/' }, { label: t('employee.title') }]}
      />
      <PageHeader
        title={t('employee.title')}
        actions={
          <button className="soft" onClick={state.reload}>
            <RefreshCw size={16} />
            {t('common.refresh')}
          </button>
        }
      />
      <div className="card toolbar-card">
        <label className="toolbar-field">
          <span>
            <CalendarDays size={15} aria-hidden="true" />
            {t('employee.dateAria')}
          </span>
          <input
            aria-label={t('employee.dateAria')}
            type="date"
            value={day}
            onChange={(e) => date(e.target.value)}
          />
        </label>
        <button className="soft" onClick={() => date(localDay())}>
          {t('common.today')}
        </button>
      </div>
      {counts.length > 0 && (
        <div className="status-strip" aria-live="polite">
          {counts.map((item) => (
            <span className="status-count" key={item.status}>
              <Pill status={item.status} />
              <strong>{item.count}</strong>
            </span>
          ))}
        </div>
      )}
      <ErrorBox error={error} />
      {!state.data ? (
        <Wait state={state} />
      ) : !state.data.length ? (
        <Empty icon={<ClipboardList />}>{t('employee.empty')}</Empty>
      ) : (
        <div className="job-list">
          {state.data.map((j) => (
            <article className="card job-card" key={j.id}>
              <div className="job-time">
                <strong>{time(j.start_at)}</strong>
                <span>{time(j.end_at)}</span>
                <small>
                  <Clock size={13} aria-hidden="true" />
                </small>
              </div>
              <div className="job-body stack">
                <div className="spread">
                  <h3>{j.service_name}</h3>
                  <Pill status={j.status} />
                </div>
                {j.addon_names.length > 0 && (
                  <div className="chip-row">
                    {j.addon_names.map((name) => (
                      <span className="chip" key={name}>
                        {name}
                      </span>
                    ))}
                  </div>
                )}
                <p className="meta-line job-address">
                  <MapPin size={16} aria-hidden="true" />
                  {j.service_address}
                </p>
                {['assigned', 'in_progress'].includes(j.status) && (
                  <div className="job-actions">
                    <button disabled={busy} onClick={() => advance(j)}>
                      {j.status === 'assigned' ? (
                        <Play size={16} aria-hidden="true" />
                      ) : (
                        <Check size={16} aria-hidden="true" />
                      )}
                      {j.status === 'assigned' ? t('employee.start') : t('employee.finish')}
                    </button>
                  </div>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
