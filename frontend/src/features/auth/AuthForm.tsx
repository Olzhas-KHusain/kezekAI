import { useState, type FormEvent } from 'react'
import { ArrowRight, Tag } from 'lucide-react'
import { api, issue, type Session, type User } from '../../api'
import { Brand, ErrorBox, LangSwitch, PasswordInput, ThemeSwitch } from '../../components/Common'
import { useI18n } from '../../i18n'

export function Credentials({ register }: { register: boolean }) {
  const { t } = useI18n()
  return (
    <>
      {register && (
        <label>
          {t('auth.name')}
          <input
            required
            name="name"
            autoComplete="name"
            maxLength={160}
            placeholder={t('auth.namePlaceholder')}
          />
        </label>
      )}
      <label>
        {t('auth.email')}
        <input type="email" name="email" required autoComplete="email" placeholder="name@example.com" />
      </label>
      <label>
        {t('auth.password')}
        <PasswordInput
          name="password"
          required
          minLength={register ? 8 : 1}
          maxLength={256}
          placeholder={t(register ? 'auth.passwordNew' : 'auth.passwordEnter')}
          autoComplete={register ? 'new-password' : 'current-password'}
        />
      </label>
    </>
  )
}

export function AuthForm({ done, compact = false }: { done: (u: User) => void; compact?: boolean }) {
  const { t } = useI18n()
  const [register, setRegister] = useState(false),
    [pending, setPending] = useState(false),
    [error, setError] = useState('')
  async function send(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (pending) return
    setPending(true)
    setError('')
    try {
      done(
        (
          await api<Session>(
            register ? '/auth/register' : '/auth/token',
            'POST',
            Object.fromEntries(new FormData(e.currentTarget)),
          )
        ).user,
      )
    } catch (e) {
      setError(issue(e))
    } finally {
      setPending(false)
    }
  }
  return (
    <form className="stack" onSubmit={send}>
      <h2>
        {register
          ? t('auth.registerTitle')
          : compact
            ? t('auth.loginCompact')
            : t('auth.welcomeBack')}
      </h2>
      {!compact && <p>{t('auth.subtitle')}</p>}
      <Credentials register={register} />
      <ErrorBox error={error} />
      <button disabled={pending}>
        {pending ? t('auth.waiting') : register ? t('auth.createAccount') : t('auth.login')}
        <ArrowRight size={17} />
      </button>
      {!register && (
        <a className="link" href="/reset">
          {t('auth.forgot')}
        </a>
      )}
      <button
        type="button"
        className="link"
        onClick={() => {
          setRegister(!register)
          setError('')
        }}
      >
        {register ? t('auth.haveAccount') : t('auth.registerAsCustomer')}
      </button>
    </form>
  )
}
export function AuthScreen({ done }: { done: (u: User) => void }) {
  const { t } = useI18n()
  return (
    <main className="welcome">
      <section>
        <Brand />
        <div className="welcome-copy">
          <h1>
            {t('welcome.line1')}
            <br />
            {t('welcome.line2')}
          </h1>
          <p>{t('welcome.subtitle')}</p>
        </div>
        <div className="illustration" aria-hidden>
          <div className="sheet">
            <i />
            <i />
            <i />
            <i />
            <i />
            <i />
            <i />
            <i />
          </div>
          <div className="dial">
            <i />
            <b />
          </div>
        </div>
      </section>
      <div className="auth-pane">
        <div>
          <div className="auth-lang">
            <LangSwitch />
            <ThemeSwitch />
          </div>
          <AuthForm done={done} />
          <hr />
          <p>{t('welcome.provider')}</p>
          <a className="button soft" href="/setup">
            {t('welcome.createBusiness')} <ArrowRight size={16} />
          </a>
          <a className="button view-pricing" href="/pricing">
            <Tag size={18} aria-hidden="true" /> {t('welcome.viewPricing')}
          </a>
        </div>
      </div>
    </main>
  )
}
