import { useEffect, useState } from 'react'
import { ArrowUpRight, Bell, CalendarDays, ChevronDown, Clock3, Compass, LogOut, Menu, Settings2, Sparkles, Users, WandSparkles, X } from 'lucide-react'
import { api, clearSession, getSavedUser, saveSession, type User } from './api'
import { AuthScreen } from './features/auth/AuthForm'
import { AdminPage } from './features/admin/AdminPage'
import { CustomerPage } from './features/customer/CustomerPage'
import { EmployeePage } from './features/employee/EmployeePage'
import { Brand, roleName } from './components/Common'

export function Workspace() {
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
