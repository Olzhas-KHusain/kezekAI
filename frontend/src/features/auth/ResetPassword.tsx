import { useState, type FormEvent } from 'react'
import { api, issue } from '../../api'
import { Brand, ErrorBox, LangSwitch, ThemeSwitch } from '../../components/Common'
import { useI18n } from '../../i18n'

export function ResetPassword() {
  const { t } = useI18n()
  const [step, setStep] = useState<'request' | 'confirm' | 'done'>('request')
  const [email, setEmail] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  async function requestCode(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (pending) return
    const form = new FormData(e.currentTarget)
    const value = String(form.get('email') || '').trim()
    setPending(true)
    setError('')
    try {
      await api('/auth/password/reset', 'POST', { email: value })
      setEmail(value)
      setStep('confirm')
    } catch (err) {
      setError(issue(err))
    } finally {
      setPending(false)
    }
  }

  async function confirm(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (pending) return
    const form = new FormData(e.currentTarget)
    setPending(true)
    setError('')
    try {
      await api('/auth/password/reset/confirm', 'POST', {
        email,
        code: String(form.get('code') || '').trim(),
        password: String(form.get('password') || ''),
      })
      setStep('done')
    } catch (err) {
      setError(issue(err))
    } finally {
      setPending(false)
    }
  }

  return (
    <main className="narrow stack">
      <div className="spread">
        <Brand />
        <div className="row">
          <LangSwitch />
          <ThemeSwitch />
        </div>
      </div>
      <div className="card stack">
        <h1>{t('auth.resetTitle')}</h1>
        <p>{t('auth.resetHint')}</p>
        {step === 'request' && (
          <form className="stack" onSubmit={requestCode}>
            <label>
              {t('auth.resetEmail')}
              <input
                type="email"
                name="email"
                required
                autoComplete="email"
                placeholder="name@example.com"
              />
            </label>
            <ErrorBox error={error} />
            <button disabled={pending}>
              {pending ? t('auth.waiting') : t('auth.resetSend')}
            </button>
          </form>
        )}
        {step === 'confirm' && (
          <form className="stack" onSubmit={confirm}>
            <p role="status">{t('auth.resetSent')}</p>
            <label>
              {t('auth.code')}
              <input
                name="code"
                required
                inputMode="numeric"
                pattern="[0-9]{6}"
                minLength={6}
                maxLength={6}
                autoComplete="one-time-code"
                placeholder={t('auth.codePlaceholder')}
              />
            </label>
            <label>
              {t('auth.newPassword')}
              <input
                type="password"
                name="password"
                required
                minLength={8}
                maxLength={256}
                autoComplete="new-password"
                placeholder={t('auth.passwordNew')}
              />
            </label>
            <ErrorBox error={error} />
            <button disabled={pending}>
              {pending ? t('auth.waiting') : t('auth.resetSubmit')}
            </button>
          </form>
        )}
        {step === 'done' && (
          <>
            <p role="status">{t('auth.resetDone')}</p>
            <a className="button soft" href="/account">
              {t('auth.resetBack')}
            </a>
          </>
        )}
        {step !== 'done' && (
          <a className="link" href="/account">
            {t('nav.login')}
          </a>
        )}
      </div>
    </main>
  )
}
