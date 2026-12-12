import { useEffect, useState } from 'react'
import { ArrowRight, CalendarDays, Check, Clock3 } from 'lucide-react'
import { api, formatBusinessDate, formatBusinessTime, type Job, type User } from '../../api'
import { StatusPill, Empty } from '../../components/Common'

export function EmployeePage({ user, setError }: { user: User; setError: (value: string) => void }) {
  const cacheKey = `kezekai-jobs-${user.id}`
  const saved = localStorage.getItem(cacheKey)
  const cached = saved ? JSON.parse(saved) as { jobs: Job[]; syncedAt: string } : null
  const [jobs, setJobs] = useState<Job[]>(cached?.jobs || [])
  const [syncedAt, setSyncedAt] = useState(cached?.syncedAt || '')
  const [offline, setOffline] = useState(!navigator.onLine)
  const [busyId, setBusyId] = useState('')
  const refresh = () => {
    if (!navigator.onLine) { setOffline(true); return }
    api<Job[]>('/employee/jobs').then((data) => { const timestamp = new Date().toISOString(); setJobs(data); setSyncedAt(timestamp); setOffline(false); localStorage.setItem(cacheKey, JSON.stringify({ jobs: data, syncedAt: timestamp })) }).catch((e) => setError(e.message))
  }
  useEffect(() => { const onOnline = () => refresh(); const onOffline = () => setOffline(true); window.addEventListener('online', onOnline); window.addEventListener('offline', onOffline); refresh(); return () => { window.removeEventListener('online', onOnline); window.removeEventListener('offline', onOffline) } }, [user.id])
  async function advance(job: Job) {
    const next = job.status === 'assigned' ? 'in_progress' : 'completed'
    setBusyId(job.id)
    try { await api(`/employee/jobs/${job.id}/status`, { method: 'POST', headers: { 'Idempotency-Key': crypto.randomUUID() }, body: JSON.stringify({ status: next }) }); refresh() }
    catch (e) { setError((e as Error).message) } finally { setBusyId('') }
  }
  return <><div className="page-heading"><div><div className="eyebrow"><span className={`live-dot ${offline ? 'offline-dot' : ''}`} /> СМЕНА</div><h1>Мои задания</h1><p>Только работа, назначенная вам. Для изменений нужно подключение к интернету.</p></div><div className={`online-pill ${offline ? 'offline-pill' : ''}`}><i /> {offline ? 'Офлайн · только просмотр' : 'Онлайн'}</div></div><div className={`employee-banner ${offline ? 'employee-banner-stale' : ''}`}><div className="employee-banner-icon"><CalendarDays size={20} /></div><div><strong>Расписание на сегодня</strong><span>{jobs.length} заданий · часовой пояс Алматы</span></div><div className="sync-state"><span className={`status-dot ${offline ? '' : 'status-ok'}`} /> {offline ? `Кэш от ${syncedAt ? formatBusinessDate(syncedAt, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : 'не синхронизирован'}` : syncedAt ? `Обновлено ${formatBusinessTime(syncedAt)}` : 'Данные актуальны'}</div></div><section className="employee-job-list">{jobs.length ? jobs.map((job) => <article className="panel employee-job" key={job.id}><div className="job-time"><Clock3 size={16} /> <span>Запись {job.booking_id.slice(0, 8)}</span></div><div className="job-detail"><strong>{job.status === 'assigned' ? 'Ожидает начала' : job.status === 'in_progress' ? 'В работе' : 'Завершено'}</strong><span>Задача #{job.id.slice(0, 6)}</span></div><StatusPill status={job.status} />{job.status !== 'completed' && <button className="button button-primary" disabled={offline || busyId === job.id} onClick={() => advance(job)}>{job.status === 'assigned' ? 'Начать работу' : 'Завершить'} <ArrowRight size={15} /></button>}</article>) : <div className="panel"><Empty icon={<Check size={20} />} title={offline ? 'Нет сохранённых заданий' : 'Новых заданий нет'} body={offline ? 'Подключитесь к интернету, чтобы загрузить расписание.' : 'Назначенные вам записи появятся здесь.'} /></div>}</section></>
}
