import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import {
  ArrowRight, ArrowUpRight, Bell, CalendarDays, Check,
  ChevronDown, Clock3, Compass, Link2, LogOut, MapPin, Menu, Plus, Search,
  Settings2, ShieldCheck, Sparkles, Users, WandSparkles, X,
} from 'lucide-react'
import { api, clearSession, formatBusinessDate, formatBusinessTime, getSavedUser, localBusinessDate, saveSession, type Booking, type Business, type Job, type Recommendation, type Service, type Session, type Slot, type User } from './api'

type AuthMode = 'login' | 'register'
type HoursEntry = { weekday: number; opens_at: string; closes_at: string }
type EmployeeHoursEntry = HoursEntry & { employee_user_id: string }
type ScheduleData = { timezone: string; business_hours: HoursEntry[]; employee_hours: EmployeeHoursEntry[] }
const dayOffset = (date: string, amount: number) => { const [year, month, day] = date.split('-').map(Number); return new Date(Date.UTC(year, month - 1, day + amount)).toISOString().slice(0, 10) }
const weekdayOffset = (date: string) => (new Date(`${date}T00:00:00Z`).getUTCDay() + 6) % 7
const businessDateKey = (value: string) => {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Almaty', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date(value))
  const part = (type: string) => parts.find((item) => item.type === type)?.value || ''
  return `${part('year')}-${part('month')}-${part('day')}`
}

export default function App() {
  const slug = window.location.pathname.match(/^\/book\/([^/]+)/)?.[1]
  return slug ? <PublicBooking slug={decodeURIComponent(slug)} /> : <Workspace />
}

function Brand({ light = false }: { light?: boolean }) {
  return <div className={`brand ${light ? 'brand-light' : ''}`}><span className="brand-mark"><span /><span /><span /></span><span>kezek<span className="brand-ai">AI</span></span></div>
}

function mapsUrl(address?: string | null) {
  return address ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(address)}` : null
}

function Workspace() {
  const [user, setUser] = useState<User | null>(getSavedUser())
  const [section, setSection] = useState('Обзор')
  const [menuOpen, setMenuOpen] = useState(false)
  const [error, setError] = useState('')
  const [businessSlug, setBusinessSlug] = useState('')
  useEffect(() => {
    api<User>('/auth/me').then(setUser).catch(() => {
      if (navigator.onLine) { clearSession(); setUser(null) }
    })
  }, [])
  useEffect(() => {
    if (user?.role === 'admin') api<{ slug: string }>('/admin/business').then((business) => setBusinessSlug(business.slug)).catch(() => setBusinessSlug(''))
  }, [user?.id, user?.role])

  if (!user) return <AuthScreen onAuth={(session) => setUser(saveSession(session))} />

  const nav = user.role === 'admin'
    ? [{ label: 'Обзор', icon: Compass }, { label: 'Календарь', icon: CalendarDays }, { label: 'Записи', icon: CalendarDays }, { label: 'График', icon: Clock3 }, { label: 'Услуги', icon: Sparkles }, { label: 'Команда', icon: Users }, { label: 'Интеграции', icon: Settings2 }]
    : user.role === 'employee'
      ? [{ label: 'Мои задания', icon: CalendarDays }]
      : [{ label: 'Мои записи', icon: CalendarDays }]

  return <div className="app-shell">
    <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
      <div className="side-top"><Brand /><button className="icon-button mobile-only" onClick={() => setMenuOpen(false)} aria-label="Закрыть меню"><X size={18} /></button></div>
      <div className="business-switch"><div className="business-avatar">{user.role === 'admin' ? 'K' : user.name.slice(0, 1).toUpperCase()}</div><div className="business-label"><strong>{user.role === 'admin' ? 'Мой бизнес' : user.name}</strong><small>{roleName(user.role)}</small></div><ChevronDown size={15} /></div>
      <div className="nav-caption">РАБОЧЕЕ ПРОСТРАНСТВО</div>
      <nav className="side-nav">{nav.map((item) => <button key={item.label} className={`nav-item ${section === item.label ? 'active' : ''}`} onClick={() => { setSection(item.label); setMenuOpen(false) }}><item.icon size={17} strokeWidth={1.8} /><span>{item.label}</span>{item.label === 'Записи' && <span className="nav-count">3</span>}</button>)}</nav>
      <div className="side-bottom"><div className="help-card"><div className="help-icon"><WandSparkles size={16} /></div><strong>Запись без переписки</strong><p>Поделитесь ссылкой — клиенты выберут услугу и свободное время сами.</p><a href={user.role === 'admin' && businessSlug ? `/book/${businessSlug}` : '#'}>Открыть публичную страницу <ArrowUpRight size={13} /></a></div><button className="profile-button" onClick={() => { api('/auth/logout', { method: 'POST' }).finally(() => { clearSession(); setUser(null) }) }}><span className="profile-avatar">{user.name.slice(0, 1).toUpperCase()}</span><span className="profile-copy"><strong>{user.name}</strong><small>{user.email}</small></span><LogOut size={16} /></button></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><button className="icon-button mobile-only" onClick={() => setMenuOpen(true)} aria-label="Открыть меню"><Menu size={19} /></button><div className="crumb">Рабочее пространство <span>/</span> <strong>{section}</strong></div><div className="top-actions"><span className="today-label">{new Intl.DateTimeFormat('ru-RU', { timeZone: 'Asia/Almaty', weekday: 'short', day: 'numeric', month: 'long' }).format(new Date())}</span><button className="icon-button notification-button" aria-label="Уведомления"><Bell size={17} /><i /></button><div className="top-avatar">{user.name.slice(0, 1).toUpperCase()}</div></div></header>
      <div className="page-content">
        {error && <div className="toast-error">{error}<button onClick={() => setError('')}><X size={15} /></button></div>}
        {user.role === 'admin' ? <AdminPage section={section} user={user} setSection={setSection} setError={setError} /> : user.role === 'employee' ? <EmployeePage user={user} setError={setError} /> : <CustomerPage setError={setError} />}
      </div>
    </main>
  </div>
}

function AdminPage({ section, user, setSection, setError }: { section: string; user: User; setSection: (value: string) => void; setError: (value: string) => void }) {
  const [bookings, setBookings] = useState<Booking[]>([])
  const [services, setServices] = useState<Service[]>([])
  const [team, setTeam] = useState<{ id: string; name: string; role: string }[]>([])
  const [schedule, setSchedule] = useState<ScheduleData>({ timezone: 'Asia/Almaty', business_hours: [], employee_hours: [] })
  const [integrations, setIntegrations] = useState<Record<string, string>>({})
  const [business, setBusiness] = useState<{ name: string; slug: string; address?: string | null } | null>(null)
  const [calendarDate, setCalendarDate] = useState(localBusinessDate())
  const [showServiceForm, setShowServiceForm] = useState(false)
  const [showEmployeeForm, setShowEmployeeForm] = useState(false)
  const [saving, setSaving] = useState(false)
  const [serviceForm, setServiceForm] = useState({ name: '', description: '', duration_minutes: 45, buffer_minutes: 0 })
  const [employeeForm, setEmployeeForm] = useState({ name: '', email: '', temporary_password: '' })
  const refresh = () => {
    Promise.all([
      api<Booking[]>('/admin/bookings'), api<Service[]>('/admin/services'),
      api<typeof team>('/admin/team'), api<Record<string, string>>('/admin/integrations'),
      api<{ name: string; slug: string; address?: string | null }>('/admin/business'),
      api<ScheduleData>('/admin/hours'),
    ]).then(([b, s, t, i, businessValue, scheduleValue]) => { setBookings(b); setServices(s); setTeam(t); setIntegrations(i); setBusiness(businessValue); setSchedule({ ...scheduleValue, business_hours: scheduleValue.business_hours.map((row) => ({ ...row, opens_at: row.opens_at.slice(0, 5), closes_at: row.closes_at.slice(0, 5) })), employee_hours: scheduleValue.employee_hours.map((row) => ({ ...row, opens_at: row.opens_at.slice(0, 5), closes_at: row.closes_at.slice(0, 5) })) }) }).catch((e) => setError(e.message))
  }
  useEffect(() => { refresh() }, [])
  const today = localBusinessDate()
  const todaysBookings = bookings.filter((booking) => localBusinessDate(new Date(booking.start_at)) === today)
  const requested = bookings.filter((booking) => booking.status === 'requested')
  const nextBooking = [...bookings].filter((booking) => booking.status !== 'cancelled').sort((a, b) => a.start_at.localeCompare(b.start_at))[0]
  const calendarStart = dayOffset(calendarDate, -weekdayOffset(calendarDate))
  const calendarDays = Array.from({ length: 7 }, (_, index) => dayOffset(calendarStart, index))
  const title = section === 'Обзор' ? 'Добрый день' : section

  async function confirmBooking(booking: Booking) {
    if (!team.length) { setError('Сначала добавьте сотрудника через локальное управление доступом.'); return }
    try {
      await api(`/admin/bookings/${booking.id}/confirm`, { method: 'POST', body: JSON.stringify({ employee_user_id: team.find((member) => member.role === 'employee')?.id }) })
      refresh()
    } catch (e) { setError((e as Error).message) }
  }
  async function createService(event: FormEvent) {
    event.preventDefault(); setSaving(true)
    try {
      await api('/admin/services', { method: 'POST', body: JSON.stringify(serviceForm) })
      setServiceForm({ name: '', description: '', duration_minutes: 45, buffer_minutes: 0 }); setShowServiceForm(false); refresh()
    } catch (e) { setError((e as Error).message) } finally { setSaving(false) }
  }
  async function addEmployee(event: FormEvent) {
    event.preventDefault(); setSaving(true)
    try {
      await api('/admin/team', { method: 'POST', body: JSON.stringify(employeeForm) })
      setEmployeeForm({ name: '', email: '', temporary_password: '' }); setShowEmployeeForm(false); refresh()
    } catch (e) { setError((e as Error).message) } finally { setSaving(false) }
  }
  function updateBusinessHours(weekday: number, field: 'opens_at' | 'closes_at', value: string) {
    const existing = schedule.business_hours.find((row) => row.weekday === weekday)
    const next = existing ? { ...existing, [field]: value } : { weekday, opens_at: '09:00', closes_at: '18:00', [field]: value }
    setSchedule((current) => ({ ...current, business_hours: current.business_hours.filter((row) => row.weekday !== weekday).concat(next) }))
  }
  function toggleBusinessDay(weekday: number, enabled: boolean) {
    if (enabled) updateBusinessHours(weekday, 'opens_at', schedule.business_hours.find((row) => row.weekday === weekday)?.opens_at || '09:00')
    else setSchedule((current) => ({ ...current, business_hours: current.business_hours.filter((row) => row.weekday !== weekday) }))
  }
  function updateEmployeeHours(employeeId: string, weekday: number, field: 'opens_at' | 'closes_at', value: string) {
    const existing = schedule.employee_hours.find((row) => row.employee_user_id === employeeId && row.weekday === weekday)
    const next = existing ? { ...existing, [field]: value } : { employee_user_id: employeeId, weekday, opens_at: '09:00', closes_at: '18:00', [field]: value }
    setSchedule((current) => ({ ...current, employee_hours: current.employee_hours.filter((row) => row.employee_user_id !== employeeId || row.weekday !== weekday).concat(next) }))
  }
  function toggleEmployeeDay(employeeId: string, weekday: number, enabled: boolean) {
    if (enabled) updateEmployeeHours(employeeId, weekday, 'opens_at', schedule.employee_hours.find((row) => row.employee_user_id === employeeId && row.weekday === weekday)?.opens_at || '09:00')
    else setSchedule((current) => ({ ...current, employee_hours: current.employee_hours.filter((row) => row.employee_user_id !== employeeId || row.weekday !== weekday) }))
  }
  async function saveSchedule() {
    setSaving(true)
    try { await api('/admin/hours', { method: 'PUT', body: JSON.stringify({ business_hours: schedule.business_hours, employee_hours: schedule.employee_hours }) }); setError(''); refresh() }
    catch (e) { setError((e as Error).message) } finally { setSaving(false) }
  }
  const weekdays = [{ value: 0, label: 'Вс' }, { value: 1, label: 'Пн' }, { value: 2, label: 'Вт' }, { value: 3, label: 'Ср' }, { value: 4, label: 'Чт' }, { value: 5, label: 'Пт' }, { value: 6, label: 'Сб' }]
  function scheduleRows(entries: HoursEntry[], update: (weekday: number, field: 'opens_at' | 'closes_at', value: string) => void, toggle: (weekday: number, enabled: boolean) => void, key: string) {
    return <div className="hours-grid">{weekdays.map((day) => { const entry = entries.find((row) => row.weekday === day.value); return <div className="hours-row" key={`${key}-${day.value}`}><label className="hours-day"><input type="checkbox" checked={Boolean(entry)} onChange={(event) => toggle(day.value, event.target.checked)} /><span>{day.label}</span></label><input type="time" aria-label={`${day.label}: начало`} disabled={!entry} value={entry?.opens_at || '09:00'} onChange={(event) => update(day.value, 'opens_at', event.target.value)} /><span className="hours-separator">—</span><input type="time" aria-label={`${day.label}: окончание`} disabled={!entry} value={entry?.closes_at || '18:00'} onChange={(event) => update(day.value, 'closes_at', event.target.value)} /></div> })}</div>
  }

  return <>
    <div className="page-heading"><div><div className="eyebrow"><span className="live-dot" /> ВАШЕ ПРОСТРАНСТВО</div><h1>{title}{section === 'Обзор' ? ', ' + user.name.split(' ')[0] : ''}</h1><p>{section === 'Обзор' ? 'Всё важное по расписанию и записям — в одном месте.' : pageSubtitle(section)}</p></div>{section === 'Услуги' && <button className="button button-primary" onClick={() => setShowServiceForm(true)}><Plus size={17} /> Добавить услугу</button>}{section === 'Команда' && <button className="button button-primary" onClick={() => setShowEmployeeForm(true)}><Plus size={17} /> Добавить сотрудника</button>}</div>
    {section === 'Обзор' && <>
      <div className="welcome-strip"><div className="welcome-copy"><span className="welcome-kicker">ПРОСТО ДЕЛИТЬСЯ. ЛЕГКО ЗАПИСЫВАТЬСЯ.</span><h2>Ваше время — для работы,<br />а не для переписки.</h2><p>Клиенты сами выберут услугу и свободное время по ссылке.</p><div className="welcome-actions"><button className="button button-dark" onClick={() => setSection('График')}>Настроить график <ArrowRight size={16} /></button><button className="link-button" onClick={() => business && navigator.clipboard?.writeText(`${window.location.origin}/book/${business.slug}`)}><Link2 size={15} /> Скопировать ссылку</button></div></div><div className="welcome-art" aria-hidden="true"><div className="art-circle art-circle-one" /><div className="art-circle art-circle-two" /><div className="art-spark"><Sparkles size={27} /></div><div className="mini-booking"><span className="mini-booking-check"><Check size={13} /></span><div><strong>Запись подтверждена</strong><small>Сегодня · 14:30</small></div><span className="mini-avatar">A</span></div><div className="mini-calendar"><div className="mini-cal-head"><span>ОКТЯБРЬ</span><CalendarDays size={14} /></div><div className="mini-days"><span>ПН</span><span>ВТ</span><span>СР</span><span>ЧТ</span><span>ПТ</span><b>12</b><b>13</b><b>14</b><b>15</b><b>16</b></div></div></div></div>
      <div className="metric-grid"><Metric icon={<CalendarDays size={17} />} label="Сегодня" value={String(todaysBookings.length).padStart(2, '0')} note="записи" color="mint" /><Metric icon={<Clock3 size={17} />} label="Нужно подтвердить" value={String(requested.length).padStart(2, '0')} note="новые заявки" color="amber" /><Metric icon={<Users size={17} />} label="Команда" value={String(team.filter((member) => member.role === 'employee').length).padStart(2, '0')} note="сотрудника" color="blue" /><Metric icon={<Sparkles size={17} />} label="Услуги" value={String(services.length).padStart(2, '0')} note="в каталоге" color="lilac" /></div>
      <div className="dashboard-grid"><section className="panel schedule-panel"><div className="panel-heading"><div><span className="eyebrow">РАСПИСАНИЕ</span><h3>Ближайшие записи</h3></div><button className="text-link" onClick={() => setSection('Записи')}>Все записи <ArrowRight size={14} /></button></div>{nextBooking ? <BookingRow booking={nextBooking} services={services} /> : <Empty icon={<CalendarDays size={20} />} title="Пока нет записей" body="Когда клиенты забронируют время, они появятся здесь." />}{requested.slice(0, 2).filter((booking) => booking.id !== nextBooking?.id).map((booking) => <BookingRow key={booking.id} booking={booking} services={services} />)}</section><section className="panel insights-panel"><div className="panel-heading"><div><span className="eyebrow">БЫСТРЫЙ ДОСТУП</span><h3>Ваш бизнес</h3></div><Compass size={17} className="muted-icon" /></div><div className="business-card"><div className="business-card-icon"><MapPin size={17} /></div><div><strong>{business?.name || 'Ваш бизнес'}</strong><p>{business?.address || 'Добавьте адрес, чтобы клиенты нашли вас'}</p>{mapsUrl(business?.address) && <a className="map-link" href={mapsUrl(business?.address)!} target="_blank" rel="noreferrer">Показать на карте <ArrowUpRight size={12} /></a>}</div></div><a className="public-link-card" href={business ? `/book/${business.slug}` : '#'}><span><span className="public-link-icon"><Link2 size={16} /></span><span><strong>Публичная страница</strong><small>{business ? `/book/${business.slug}` : 'Укажите ссылку бизнеса'}</small></span></span><ArrowUpRight size={16} /></a><div className="integration-status"><div><span className={`status-dot ${integrations.telegram === 'configured' ? 'status-ok' : ''}`} /><span>Telegram</span></div><span>{integrations.telegram === 'configured' ? 'Подключён' : 'Не настроен'}</span></div><div className="integration-status"><div><span className="status-dot" /><span>Календарь и карты</span></div><span>Не настроены</span></div></section></div>
    </>}
    {section === 'Записи' && <section className="panel table-panel"><div className="panel-heading"><div><span className="eyebrow">УПРАВЛЕНИЕ РАСПИСАНИЕМ</span><h3>Все записи <span className="count-badge">{bookings.length}</span></h3></div><div className="table-tools"><button className="button button-outline"><Search size={16} /> Поиск</button><button className="button button-outline"><CalendarDays size={16} /> Все даты</button></div></div>{bookings.length ? <div className="booking-list">{bookings.map((booking) => <div className="booking-list-row" key={booking.id}><div className="booking-time"><strong>{formatBusinessTime(booking.start_at)}</strong><span>{formatBusinessDate(booking.start_at, { day: 'numeric', month: 'short' })}</span></div><div className="booking-service"><strong>{services.find((service) => service.id === booking.service_id)?.name || 'Услуга'}</strong><span>Клиент · {booking.id.slice(0, 8)}</span></div><StatusPill status={booking.status} /><div className="booking-actions">{booking.status === 'requested' && <button className="button button-small button-primary" onClick={() => confirmBooking(booking)}>Подтвердить</button>}<button className="icon-button" aria-label="Открыть запись"><ArrowUpRight size={15} /></button></div></div>)}</div> : <Empty icon={<CalendarDays size={20} />} title="Список пока пуст" body="Записи по вашей публичной ссылке появятся здесь." />}</section>}
    {section === 'Календарь' && <section className="panel table-panel calendar-panel"><div className="panel-heading"><div><span className="eyebrow">НЕДЕЛЯ · {schedule.timezone}</span><h3>Календарь записей</h3><p>Время отображается по часовому поясу бизнеса.</p></div><label className="date-input-wrap"><CalendarDays size={15} /><input aria-label="Выбрать дату недели" type="date" value={calendarDate} onChange={(event) => setCalendarDate(event.target.value)} /></label></div><div className="calendar-week">{calendarDays.map((date) => { const dayBookings = bookings.filter((booking) => businessDateKey(booking.start_at) === date && booking.status !== 'cancelled').sort((a, b) => a.start_at.localeCompare(b.start_at)); return <section className={`calendar-day ${date === localBusinessDate() ? 'calendar-day-today' : ''}`} key={date}><h4>{new Intl.DateTimeFormat('ru-RU', { timeZone: 'UTC', weekday: 'short', day: 'numeric', month: 'short' }).format(new Date(`${date}T12:00:00Z`))}</h4>{dayBookings.length ? dayBookings.map((booking) => <article className={`calendar-booking calendar-booking-${booking.status}`} key={booking.id}><strong>{formatBusinessTime(booking.start_at)}</strong><span>{services.find((service) => service.id === booking.service_id)?.name || 'Услуга'}</span><small>{booking.status === 'requested' ? 'Ожидает подтверждения' : 'Подтверждена'}</small>{booking.status === 'requested' && <button className="button button-small button-primary" onClick={() => confirmBooking(booking)}>Подтвердить</button>}</article>) : <p className="calendar-empty">Нет записей</p>}</section> })}</div></section>}
    {section === 'График' && <section className="panel table-panel hours-panel"><div className="panel-heading"><div><span className="eyebrow">ЧАСОВОЙ ПОЯС {schedule.timezone}</span><h3>Рабочие часы</h3><p>Свободный слот доступен только в часы бизнеса и выбранного сотрудника.</p></div><button className="button button-primary" onClick={saveSchedule} disabled={saving}>{saving ? 'Сохраняем…' : 'Сохранить график'}</button></div><section className="hours-section"><h4>График бизнеса</h4>{scheduleRows(schedule.business_hours, updateBusinessHours, toggleBusinessDay, 'business')}</section>{team.filter((member) => member.role === 'employee').map((member) => <section className="hours-section" key={member.id}><h4>{member.name}</h4>{scheduleRows(schedule.employee_hours.filter((row) => row.employee_user_id === member.id), (weekday, field, value) => updateEmployeeHours(member.id, weekday, field, value), (weekday, enabled) => toggleEmployeeDay(member.id, weekday, enabled), member.id)}</section>)}{!team.some((member) => member.role === 'employee') && <Empty icon={<Users size={20} />} title="Сначала добавьте сотрудника" body="Для публичной записи нужен сотрудник с настроенным графиком." />}</section>}
    {section === 'Услуги' && <section className="panel table-panel"><div className="panel-heading"><div><span className="eyebrow">КАТАЛОГ БИЗНЕСА</span><h3>Услуги <span className="count-badge">{services.length}</span></h3></div></div>{services.length ? <div className="service-grid">{services.map((service, index) => <div className="service-card" key={service.id}><div className={`service-symbol service-symbol-${index % 4}`}><Sparkles size={18} /></div><div className="service-card-top"><span className="service-duration"><Clock3 size={13} /> {service.duration_minutes} мин</span><button className="icon-button" aria-label="Действия с услугой"><ChevronDown size={15} /></button></div><h4>{service.name}</h4><p>{service.description || 'Описание услуги можно добавить позже.'}</p><div className="service-card-footer"><span>Буфер после записи</span><strong>{service.buffer_minutes} мин</strong></div></div>)}</div> : <Empty icon={<Sparkles size={20} />} title="Добавьте первую услугу" body="Укажите длительность и время подготовки после записи." />}</section>}
    {section === 'Команда' && <section className="panel table-panel"><div className="panel-heading"><div><span className="eyebrow">ДОСТУП К РАСПИСАНИЮ</span><h3>Команда <span className="count-badge">{team.length}</span></h3></div><div className="pending-note"><ShieldCheck size={16} /> Доступ проверяется на сервере</div></div>{team.map((member) => <div className="team-row" key={member.id}><div className="profile-avatar team-avatar">{member.name.slice(0, 1)}</div><div className="team-name"><strong>{member.name}</strong><small>{roleName(member.role as User['role'])}</small></div><span className="team-permission">{member.role === 'admin' ? 'Данные бизнеса' : 'Назначенные задания'}</span><span className="team-active"><i /> Активен</span></div>)}</section>}
    {section === 'Интеграции' && <section className="integration-grid">{[['Telegram', 'Уведомления о подтверждённых записях', integrations.telegram || 'not_configured', 'TG'], ['Календарь', 'Синхронизация рабочего расписания', integrations.calendar || 'not_configured', 'К'], ['Карты', 'Адрес и маршрут для клиента', integrations.maps || 'not_configured', 'М']].map(([name, desc, state, mark]) => <article className="panel integration-card" key={name}><div className="integration-mark">{mark}</div><div><span className="eyebrow">ИНТЕГРАЦИЯ</span><h3>{name}</h3><p>{desc}</p><span className="integration-chip"><i className={`status-dot ${state === 'configured' ? 'status-ok' : ''}`} />{state === 'configured' ? 'Подключена' : 'Ожидает настройки'}</span></div><button className="button button-outline" disabled>Настроить позже</button></article>)}</section>}
    {showServiceForm && <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && setShowServiceForm(false)}><form className="modal-card" onSubmit={createService}><button type="button" className="modal-close icon-button" onClick={() => setShowServiceForm(false)} aria-label="Закрыть"><X size={18} /></button><span className="eyebrow">НОВАЯ УСЛУГА</span><h2>Добавьте в каталог</h2><p>Длительность и буфер будут использованы при расчёте свободного времени.</p><label>Название<input autoFocus required value={serviceForm.name} onChange={(e) => setServiceForm({ ...serviceForm, name: e.target.value })} placeholder="Например, консультация" /></label><label>Описание<textarea value={serviceForm.description} onChange={(e) => setServiceForm({ ...serviceForm, description: e.target.value })} placeholder="Коротко расскажите об услуге" rows={3} /></label><div className="field-row"><label>Длительность, мин<input type="number" min="1" max="1440" required value={serviceForm.duration_minutes} onChange={(e) => setServiceForm({ ...serviceForm, duration_minutes: Number(e.target.value) })} /></label><label>Буфер, мин<input type="number" min="0" max="1440" value={serviceForm.buffer_minutes} onChange={(e) => setServiceForm({ ...serviceForm, buffer_minutes: Number(e.target.value) })} /></label></div><button className="button button-primary button-full" disabled={saving}>{saving ? 'Сохраняем…' : 'Сохранить услугу'}</button></form></div>}
    {showEmployeeForm && <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && setShowEmployeeForm(false)}><form className="modal-card" onSubmit={addEmployee}><button type="button" className="modal-close icon-button" onClick={() => setShowEmployeeForm(false)} aria-label="Закрыть"><X size={18} /></button><span className="eyebrow">КОМАНДА</span><h2>Добавьте сотрудника</h2><p>Создайте учётную запись и передайте сотруднику временный пароль безопасным способом.</p><label>Имя<input autoFocus required value={employeeForm.name} onChange={(e) => setEmployeeForm({ ...employeeForm, name: e.target.value })} /></label><label>Электронная почта<input type="email" required value={employeeForm.email} onChange={(e) => setEmployeeForm({ ...employeeForm, email: e.target.value })} /></label><label>Временный пароль<input type="password" minLength={12} required value={employeeForm.temporary_password} onChange={(e) => setEmployeeForm({ ...employeeForm, temporary_password: e.target.value })} /></label><button className="button button-primary button-full" disabled={saving}>{saving ? 'Создаём…' : 'Создать аккаунт'}</button></form></div>}
  </>
}

function EmployeePage({ user, setError }: { user: User; setError: (value: string) => void }) {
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

function CustomerPage({ setError }: { setError: (value: string) => void }) {
  const [bookings, setBookings] = useState<Booking[]>([])
  const refresh = () => api<Booking[]>('/bookings/mine').then(setBookings).catch((e) => setError(e.message))
  useEffect(() => { refresh() }, [])
  async function cancel(booking: Booking) {
    try { await api(`/bookings/${booking.id}/cancel`, { method: 'POST' }); refresh() } catch (e) { setError((e as Error).message) }
  }
  return <><div className="page-heading"><div><div className="eyebrow"><span className="live-dot" /> ВАШИ ЗАПИСИ</div><h1>Мои записи</h1><p>Здесь собраны все ваши бронирования.</p></div></div><section className="panel table-panel">{bookings.length ? bookings.map((booking) => <div className="booking-list-row customer-booking-row" key={booking.id}><div className="booking-time"><strong>{formatBusinessTime(booking.start_at)}</strong><span>{formatBusinessDate(booking.start_at, { day: 'numeric', month: 'short' })}</span></div><div className="booking-service"><strong>Запись {booking.id.slice(0, 8)}</strong><span>Услуга · {booking.service_id.slice(0, 6)}</span></div><StatusPill status={booking.status} />{['requested', 'confirmed'].includes(booking.status) && <button className="button button-outline button-small" onClick={() => cancel(booking)}>Отменить</button>}</div>) : <Empty icon={<CalendarDays size={20} />} title="Записей пока нет" body="Откройте публичную ссылку бизнеса, чтобы выбрать время." />}</section></>
}

function PublicBooking({ slug }: { slug: string }) {
  const [business, setBusiness] = useState<Business | null>(null)
  const [serviceId, setServiceId] = useState('')
  const [day, setDay] = useState(localBusinessDate())
  const [slots, setSlots] = useState<Slot[]>([])
  const [selected, setSelected] = useState<Slot | null>(null)
  const [description, setDescription] = useState('')
  const [recommendations, setRecommendations] = useState<Recommendation | null>(null)
  const [user, setUser] = useState<User | null>(getSavedUser())
  const [authMode, setAuthMode] = useState<AuthMode | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const service = business?.services.find((item) => item.id === serviceId)

  useEffect(() => { api<Business>(`/public/businesses/${encodeURIComponent(slug)}`).then((value) => { setBusiness(value); setServiceId(value.services[0]?.id || '') }).catch((e) => setError(e.message)) }, [slug])
  useEffect(() => {
    if (!serviceId) return
    setSelected(null)
    api<{ slots: Slot[] }>(`/public/businesses/${encodeURIComponent(slug)}/availability?service_id=${serviceId}&day=${day}`).then((data) => setSlots(data.slots)).catch((e) => { setSlots([]); setError(e.message) })
  }, [slug, serviceId, day])

  async function getRecommendation(event: FormEvent) {
    event.preventDefault(); setLoading(true); setError('')
    try { setRecommendations(await api<Recommendation>(`/public/businesses/${encodeURIComponent(slug)}/recommendations`, { method: 'POST', body: JSON.stringify({ request_text: description }) })) }
    catch (e) { setError((e as Error).message) } finally { setLoading(false) }
  }
  async function submitBooking() {
    if (!selected || !service) return
    if (!user) { setAuthMode('login'); return }
    setLoading(true); setError('')
    try {
      await api<Booking>('/bookings', { method: 'POST', headers: { 'Idempotency-Key': crypto.randomUUID() }, body: JSON.stringify({ business_slug: slug, service_id: service.id, employee_user_id: selected.employee_user_id, starts_at: selected.starts_at, request_text: description || null }) })
      setSuccess(true)
    } catch (e) { setError((e as Error).message) } finally { setLoading(false) }
  }
  function authDone(session: Session) { setUser(saveSession(session)); setAuthMode(null) }

  if (!business) return <div className="booking-loading"><Brand /><div className="loading-line" />{error && <p>{error}</p>}</div>
  return <div className="booking-page"><header className="booking-header"><a href="/"><Brand /></a><div className="booking-secure"><ShieldCheck size={15} /> Безопасная запись</div></header><main className="booking-layout"><section className="booking-intro"><span className="public-overline"><span className="public-line" /> ЗАПИСЬ ОНЛАЙН</span><h1>Выберите время,<br /><em>мы вас ждём.</em></h1><p className="booking-intro-copy">Запишитесь онлайн в удобное время. Вся информация о записи останется в вашем аккаунте.</p><div className="business-public-card"><div className="public-business-mark">{business.name.slice(0, 1)}</div><div><strong>{business.name}</strong><span><MapPin size={13} /> {business.address || 'Алматы'} · {business.timezone}</span>{mapsUrl(business.address) && <a className="map-link" href={mapsUrl(business.address)!} target="_blank" rel="noreferrer">Маршрут <ArrowUpRight size={12} /></a>}</div><ArrowUpRight size={15} /></div><div className="public-trust"><span><Check size={13} /> Заявка сохранится в аккаунте</span><span><Check size={13} /> Управление записью онлайн</span></div></section><section className="booking-form-panel">
      {success ? <div className="success-state"><div className="success-mark"><Check size={26} /></div><span className="eyebrow">ЗАЯВКА ОТПРАВЛЕНА</span><h2>Вы записаны.</h2><p>Заявка сохранена. После подтверждения бизнеса запись появится в вашем аккаунте.</p><a href="/" className="button button-dark">Перейти в аккаунт <ArrowRight size={16} /></a></div> : <>
        <div className="form-panel-head"><span className="step-count">ШАГ 01 <span>/ 03</span></span><h2>Что вас интересует?</h2><p>Выберите услугу или опишите, что вам нужно.</p></div>
        <form className="recommend-form" onSubmit={getRecommendation}><label htmlFor="request-text">Опишите свой запрос</label><div className="request-entry"><textarea id="request-text" value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Например: хочу обсудить проект или получить консультацию…" rows={3} /><button className="recommend-button" type="submit" disabled={description.trim().length < 2 || loading} aria-label="Подобрать услугу"><Sparkles size={16} /> <span>{loading ? 'Ищем…' : 'Подобрать'}</span></button></div></form>
        {recommendations?.source === 'deterministic_fallback' && <div className="fallback-note"><Sparkles size={13} /> Сейчас работает автоматический подбор по каталогу и расписанию.</div>}
        {recommendations?.candidates?.length ? <div className="recommendation-result"><span className="eyebrow">МОЖЕТ ПОДОЙТИ</span>{recommendations.candidates.map((candidate) => <button className={`recommendation-card ${serviceId === candidate.service_id ? 'selected' : ''}`} key={candidate.service_id} onClick={() => { setServiceId(candidate.service_id); setDay(localBusinessDate(new Date(candidate.starts_at))) }}><span className="recommendation-icon"><WandSparkles size={15} /></span><span><strong>{candidate.service_name}</strong><small>{formatBusinessDate(candidate.starts_at, { weekday: 'short', day: 'numeric', month: 'short' })} · {formatBusinessTime(candidate.starts_at)}</small></span><ArrowRight size={15} /></button>)}</div> : null}
        <div className="form-divider"><span>ИЛИ ВЫБЕРИТЕ УСЛУГУ</span></div><div className="service-picker">{business.services.map((item) => <button key={item.id} className={`public-service ${serviceId === item.id ? 'chosen' : ''}`} onClick={() => setServiceId(item.id)}><span className="service-radio">{serviceId === item.id && <i />}</span><span className="public-service-copy"><strong>{item.name}</strong><small>{item.duration_minutes} минут · буфер {item.buffer_minutes} мин</small></span><span className="service-price">—</span></button>)}</div>
        <div className="date-picker-row"><div><span className="eyebrow">ДАТА И ВРЕМЯ</span><strong>Выберите слот</strong></div><label className="date-input-wrap"><CalendarDays size={15} /><input type="date" min={localBusinessDate()} value={day} onChange={(e) => setDay(e.target.value)} /></label></div><div className="slots-grid">{slots.length ? slots.map((slot) => <button key={`${slot.employee_user_id}:${slot.starts_at}`} className={`slot-button ${selected?.starts_at === slot.starts_at && selected.employee_user_id === slot.employee_user_id ? 'selected-slot' : ''}`} onClick={() => setSelected(slot)}>{formatBusinessTime(slot.starts_at)}</button>) : <div className="no-slots">На эту дату нет свободного времени. Попробуйте другой день.</div>}</div>
        <div className="booking-submit-row"><span className="submit-note"><ShieldCheck size={15} /> Сначала нужна авторизация</span><button className="button button-primary" disabled={!selected || loading} onClick={submitBooking}>{loading ? 'Отправляем…' : 'Продолжить'} <ArrowRight size={16} /></button></div>
      </>}
      {error && <div className="inline-error"><span>{error}</span><button onClick={() => setError('')} aria-label="Закрыть"><X size={14} /></button></div>}
    </section></main><footer className="booking-footer"><span><Brand /></span><span>Управление расписанием от KezekAI</span><span>Алматы · UTC+5</span></footer>{authMode && <AuthModal mode={authMode} onMode={setAuthMode} onClose={() => setAuthMode(null)} onAuth={authDone} />}</div>
}

function AuthScreen({ onAuth }: { onAuth: (session: Session) => void }) {
  const [mode, setMode] = useState<AuthMode>('login')
  const [error, setError] = useState('')
  return <div className="auth-page"><div className="auth-left"><Brand light /><div className="auth-promo"><span className="eyebrow">РАБОТАТЬ ПРОЩЕ</span><h1>Порядок в расписании.<br /><em>Свободная голова.</em></h1><p>Записи, расписание команды и онлайн-бронирование — в одном рабочем пространстве.</p><div className="auth-preview"><div className="preview-dot" /><span>Расписание обновлено</span><strong>только что</strong></div></div><div className="auth-left-footer">KezekAI <span>© 2026</span></div></div><div className="auth-right"><div className="auth-card"><span className="eyebrow">ВАШЕ ПРОСТРАНСТВО</span><h2>{mode === 'login' ? 'С возвращением' : 'Создайте аккаунт'}</h2><p>{mode === 'login' ? 'Войдите, чтобы продолжить работу.' : 'Регистрация создаёт аккаунт клиента. Сотрудников добавляет администратор.'}</p><AuthForm mode={mode} onAuth={onAuth} onError={setError} />{error && <div className="inline-error"><span>{error}</span></div>}<div className="auth-switch">{mode === 'login' ? 'Ещё нет аккаунта?' : 'Уже есть аккаунт?'} <button onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>{mode === 'login' ? 'Создать аккаунт' : 'Войти'}</button></div><div className="auth-divider"><span>ВХОД ЗАЩИЩЁН СЕССИЕЙ</span></div><div className="auth-security"><ShieldCheck size={15} /> Доступ к данным проверяется на сервере</div></div></div></div>
}

function AuthModal({ mode, onMode, onClose, onAuth }: { mode: AuthMode; onMode: (mode: AuthMode) => void; onClose: () => void; onAuth: (session: Session) => void }) {
  const [error, setError] = useState('')
  return <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><div className="modal-card auth-modal"><button className="modal-close icon-button" onClick={onClose} aria-label="Закрыть"><X size={18} /></button><span className="eyebrow">{mode === 'login' ? 'ВОЙТИ И ПРОДОЛЖИТЬ' : 'СОЗДАТЬ АККАУНТ'}</span><h2>{mode === 'login' ? 'Ваш аккаунт' : 'Регистрация'}</h2><p>Для записи нужен аккаунт — так вы сможете посмотреть или отменить бронирование.</p><AuthForm mode={mode} onAuth={onAuth} onError={setError} />{error && <div className="inline-error"><span>{error}</span></div>}<div className="auth-switch">{mode === 'login' ? 'Нет аккаунта?' : 'Уже зарегистрированы?'} <button onClick={() => { onMode(mode === 'login' ? 'register' : 'login'); setError('') }}>{mode === 'login' ? 'Создать' : 'Войти'}</button></div></div></div>
}

function AuthForm({ mode, onAuth, onError }: { mode: AuthMode; onAuth: (session: Session) => void; onError: (error: string) => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [loading, setLoading] = useState(false)
  async function submit(event: FormEvent) {
    event.preventDefault(); setLoading(true); onError('')
    try { onAuth(await api<Session>(mode === 'login' ? '/auth/token' : '/auth/register', { method: 'POST', body: JSON.stringify({ email, password, ...(mode === 'register' ? { name } : {}) }) })) }
    catch (e) { onError((e as Error).message) } finally { setLoading(false) }
  }
  return <form className="auth-form" onSubmit={submit}>{mode === 'register' && <label>Как к вам обращаться<input required autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Имя и фамилия" /></label>}<label>Электронная почта<input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@example.com" /></label><label>Пароль<input type="password" required minLength={mode === 'register' ? 12 : 1} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={password} onChange={(e) => setPassword(e.target.value)} placeholder={mode === 'register' ? 'Не менее 12 символов' : 'Введите пароль'} /></label><button className="button button-dark button-full" disabled={loading}>{loading ? 'Загружаем…' : mode === 'login' ? 'Войти' : 'Создать аккаунт'} <ArrowRight size={16} /></button></form>
}

function Metric({ icon, label, value, note, color }: { icon: ReactNode; label: string; value: string; note: string; color: string }) {
  return <div className="metric-card"><span className={`metric-icon ${color}`}>{icon}</span><span className="metric-label">{label}</span><strong className="metric-value">{value}<small>{note}</small></strong><span className="metric-trend"><ArrowUpRight size={13} /> За день</span></div>
}

function BookingRow({ booking, services }: { booking: Booking; services: Service[] }) {
  const service = services.find((item) => item.id === booking.service_id)
  return <div className="booking-row"><div className="booking-avatar">{service?.name.slice(0, 1) || 'З'}</div><div className="booking-info"><strong>{service?.name || `Запись ${booking.id.slice(0, 6)}`}</strong><span>Клиент · {booking.id.slice(0, 8)}</span></div><div className="booking-time"><strong>{formatBusinessTime(booking.start_at)}</strong><span>{formatBusinessDate(booking.start_at, { day: 'numeric', month: 'short' })}</span></div><StatusPill status={booking.status} /></div>
}

function StatusPill({ status }: { status: string }) {
  const labels: Record<string, string> = { requested: 'Новая', confirmed: 'Подтверждена', cancelled: 'Отменена', completed: 'Завершена', assigned: 'Назначено', in_progress: 'В работе' }
  return <span className={`status-pill status-${status}`}><i />{labels[status] || status}</span>
}

function Empty({ icon, title, body }: { icon: ReactNode; title: string; body: string }) {
  return <div className="empty-state"><span className="empty-icon">{icon}</span><strong>{title}</strong><p>{body}</p></div>
}

function roleName(role: User['role']) {
  return role === 'admin' ? 'Администратор' : role === 'employee' ? 'Сотрудник' : 'Клиент'
}

function pageSubtitle(section: string) {
  const subtitles: Record<string, string> = { 'Календарь': 'Просматривайте бронирования в часовом поясе бизнеса.', 'Записи': 'Управляйте заявками и подтверждайте выбранное время.', 'График': 'Часы бизнеса и сотрудников определяют доступность записи.', 'Услуги': 'Каталог услуг и длительность для точного расчёта слотов.', 'Команда': 'Роли и область доступа участников бизнеса.', 'Интеграции': 'Внешние сервисы и состояние подключений.' }
  return subtitles[section] || ''
}
