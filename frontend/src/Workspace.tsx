import { useState, useEffect } from 'react'
import { accountOpened } from './analytics'
import { LogOut } from 'lucide-react'
import { api, issue, RequestError, type User } from './api'
import { NotificationSettings } from './features/NotificationSettings'
import { AccountSettings } from './features/AccountSettings'
import { Brand, ErrorBox, LangSwitch, ThemeSwitch, MobileMenuButton } from './components/Common'
import { useI18n } from './i18n'
import { AuthScreen } from './features/auth/AuthForm'
import { ResetPassword } from './features/auth/ResetPassword'
import { AdminPage } from './features/admin/AdminPage'
import { EmployeePage } from './features/employee/EmployeePage'
import { CustomerPage } from './features/customer/CustomerPage'
import { Setup } from './features/onboarding/Setup'
import { Catalog } from './features/public/Catalog'
import { PublicBooking } from './features/public/PublicBooking'
import { CompanyProfile } from './features/public/CompanyProfile'
import { PaymentSimulator } from './features/payments/PaymentSimulator'
import { ChatPage } from './features/chat/ChatPage'
import { PublicClientProfile } from './features/public/PublicClientProfile'

export function Workspace() {
  const { t } = useI18n()
  const [menuOpen, setMenuOpen] = useState(false)
  const [user, set] = useState<User | null>(),
    [error, fail] = useState('')
  useEffect(() => {
    api<User>('/auth/me')
      .then(set)
      .catch((e) => {
        if (e instanceof RequestError && e.status === 401) set(null)
        else fail(issue(e))
      })
  }, [])
  const path = location.pathname
  const isActive = (href: string) => (href === '/' ? path === '/' || path === '/catalog' : path.startsWith(href))
  const slug = path.match(/^\/book\/([\w-]+)/)?.[1]
  const payment = path.match(/^\/pay\/([\w-]+)/)?.[1]
  const company = path.match(/^\/company\/([\w-]+)/)?.[1]
  const clientProfile = path.match(/^\/client\/([\w-]+)/)?.[1]
  const catalog = path === '/' || path === '/catalog'
  useEffect(() => {
    if (!user || !['/account', '/my-bookings'].includes(path)) return
    accountOpened()
    document.addEventListener('visibilitychange', accountOpened)
    return () => document.removeEventListener('visibilitychange', accountOpened)
  }, [user, path])
  if (user === undefined)
    return (
      <main id="main">
        {error ? (
          <ErrorBox error={error} retry={() => location.reload()} />
        ) : (
          <p>{t('common.loading')}</p>
        )}
      </main>
    )
  if (!user && path === '/reset') return <ResetPassword />
  if (!user && !slug && !payment && !company && !clientProfile && path !== '/catalog')
    return path === '/setup' ? (
      <Setup />
    ) : (
      <AuthScreen done={set} />
    )
  async function logout() {
    try {
      await api('/auth/logout', 'POST')
      location.assign(slug ? location.pathname : '/')
    } catch (e) {
      fail(issue(e))
    }
  }
  return (
    <>
      <a className="skip-link" href="#main">Skip to content</a>
      <header className="workspace-header">
        <Brand />
        <MobileMenuButton open={menuOpen} onClick={() => setMenuOpen((v) => !v)} />
        <div className="workspace-controls">
          <LangSwitch />
          <ThemeSwitch />
          <a className="pricing-link" href="/pricing" aria-current={isActive('/pricing') ? 'page' : undefined}>{t('pricing.title')}</a>
        </div>
        <nav className={'workspace-nav' + (menuOpen ? ' open' : '')} aria-label="Primary">
          {user ? (
            <>
              <a href="/" aria-current={isActive('/') ? 'page' : undefined} className={isActive('/') ? 'active' : ''} onClick={() => setMenuOpen(false)}>{t('nav.catalog')}</a>
              <a href="/chat" aria-current={isActive('/chat') ? 'page' : undefined} className={isActive('/chat') ? 'active' : ''} onClick={() => setMenuOpen(false)}>{t('chat.title')}</a>
              <a href="/account" aria-current={isActive('/account') ? 'page' : undefined} className={isActive('/account') ? 'active' : ''} onClick={() => setMenuOpen(false)}>{user.name}</a>
              {user.role === 'admin' && <a href="/my-bookings" aria-current={isActive('/my-bookings') ? 'page' : undefined} className={isActive('/my-bookings') ? 'active' : ''} onClick={() => setMenuOpen(false)}>{t('nav.myBookings')}</a>}
              <button className="link" onClick={() => { setMenuOpen(false); logout() }}>
                <LogOut size={16} />
                {t('nav.logout')}
              </button>
            </>
          ) : (
            <>
              <a href="/" aria-current={isActive('/') ? 'page' : undefined} className={isActive('/') ? 'active' : ''} onClick={() => setMenuOpen(false)}>{t('nav.login')}</a>
              <a href="/setup" aria-current={isActive('/setup') ? 'page' : undefined} className={isActive('/setup') ? 'active' : ''} onClick={() => setMenuOpen(false)}>{t('nav.addBusiness')}</a>
            </>
          )}
        </nav>
      </header>
      <main id="main">
        <ErrorBox error={error} />
        {user &&
          user.role !== 'employee' &&
          !slug &&
          !payment &&
          !catalog &&
          !company &&
          !clientProfile &&
          path !== '/chat' && <NotificationSettings />}
        {user &&
          !slug &&
          !payment &&
          !catalog &&
          !company &&
          !clientProfile &&
          path !== '/chat' && <AccountSettings user={user} />}
        {payment ? (
          <PaymentSimulator id={payment} />
        ) : clientProfile ? (
          <PublicClientProfile id={clientProfile} />
        ) : company ? (
          <CompanyProfile slug={company} />
        ) : slug ? (
          <PublicBooking slug={slug} user={user} done={set} />
        ) : catalog ? (
          <Catalog />
        ) : path === '/chat' && user ? (
          <ChatPage user={user} />
        ) : path === '/my-bookings' && user?.role !== 'employee' ? (
          <CustomerPage />
        ) : user?.role === 'admin' ? (
          <AdminPage />
        ) : user?.role === 'employee' ? (
          <EmployeePage />
        ) : (
          <CustomerPage />
        )}
      </main>
    </>
  )
}
