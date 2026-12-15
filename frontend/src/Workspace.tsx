import { useState, useEffect } from 'react'
import { LogOut } from 'lucide-react'
import { api, issue, RequestError, type User } from './api'
import { WhatsAppSettings } from './features/WhatsAppSettings'
import { Brand, ErrorBox } from './components/Common'
import { AuthScreen } from './features/auth/AuthForm'
import { AdminPage } from './features/admin/AdminPage'
import { EmployeePage } from './features/employee/EmployeePage'
import { CustomerPage } from './features/customer/CustomerPage'
import { Setup } from './features/onboarding/Setup'
import { Catalog } from './features/public/Catalog'
import { PublicBooking } from './features/public/PublicBooking'
import { PaymentSimulator } from './features/payments/PaymentSimulator'

export function Workspace() {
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
  const slug = location.pathname.match(/^\/book\/([\w-]+)/)?.[1]
  const payment = location.pathname.match(/^\/pay\/([\w-]+)/)?.[1]
  if (user === undefined)
    return (
      <main>
        {error ? (
          <ErrorBox error={error} retry={() => location.reload()} />
        ) : (
          <p>Загружаем…</p>
        )}
      </main>
    )
  if (location.pathname === '/') return <Catalog user={user} />
  if (!user && !slug && !payment)
    return location.pathname === '/setup' ? (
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
      <header>
        <Brand />
        <div className="row">
          {user && (
            <>
              <a href="/">Каталог</a>
              <a href="/account">{user.name}</a>
              {user.role === "admin" && <a href="/my-bookings">Мои записи</a>}
              <button className="link" onClick={logout}>
                <LogOut size={16} />
                Выйти
              </button>
            </>
          )}
        </div>
      </header>
      <main>
        <ErrorBox error={error} />
        {user && user.role !== 'employee' && !slug && !payment && <WhatsAppSettings />}
        {payment ? (
          <PaymentSimulator id={payment} />
        ) : slug ? (
          <PublicBooking slug={slug} user={user} done={set} />
        ) : location.pathname === '/my-bookings' && user?.role !== 'employee' ? (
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
