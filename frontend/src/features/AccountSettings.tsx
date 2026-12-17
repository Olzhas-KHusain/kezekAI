import { useState, type FormEvent } from 'react'
import { ChevronDown, Mail, Send, ShieldCheck } from 'lucide-react'
import { api, issue, useData, type User } from '../api'
import { ErrorBox, PasswordInput } from '../components/Common'
import { useI18n } from '../i18n'
import { ClientProfileSettings } from './customer/ClientProfileSettings'
import { FeedbackForm } from './FeedbackForm'

type TelegramState = { available: boolean; subscribed: boolean }

export function AccountSettings({ user }: { user: User }) {
  const { t } = useI18n()
  const telegram = useData<TelegramState>('/notifications/telegram')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function changePassword(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (pending) return
    const form = e.currentTarget
    const fields = Object.fromEntries(new FormData(form))
    setPending(true)
    setError('')
    setMessage('')
    try {
      await api('/auth/password/change', 'POST', fields)
      form.reset()
      setMessage(t('account.passwordChanged'))
    } catch (err) {
      setError(issue(err))
    } finally {
      setPending(false)
    }
  }

  return (
    <div className="settings-stack stack">
      <FeedbackForm key={user.id} />
      <details className="card settings-card">
        <summary className="settings-summary">
          <span className="section-icon" aria-hidden="true">
            <ShieldCheck size={19} />
          </span>
          <span className="settings-summary-text">
            <strong>{t('account.security')}</strong>
          </span>
          <ChevronDown className="settings-chevron" size={18} aria-hidden="true" />
        </summary>
        <div className="settings-body stack">
          <p className="settings-email">
            <Mail size={16} aria-hidden="true" />
            <span>
              {t('account.email')}: <strong>{user.email}</strong>
            </span>
          </p>
          <form className="stack settings-form" onSubmit={changePassword}>
            <div className="fields fields-2">
              <label>
                {t('account.currentPassword')}
                <PasswordInput
                  name="current_password"
                  required
                  maxLength={256}
                  autoComplete="current-password"
                />
              </label>
              <label>
                {t('account.newPassword')}
                <PasswordInput
                  name="new_password"
                  required
                  minLength={8}
                  maxLength={256}
                  autoComplete="new-password"
                  placeholder={t('auth.passwordNew')}
                />
              </label>
            </div>
            <ErrorBox error={error} />
            <div className="row form-actions">
              <button disabled={pending}>
                {pending ? t('auth.waiting') : t('account.changePassword')}
              </button>
              <span role="status">{message}</span>
            </div>
          </form>
          {telegram.data && !telegram.data.subscribed && (
            <p className="notice">
              <Send size={15} aria-hidden="true" />
              <span>{t('account.telegramHint')}</span>
            </p>
          )}
        </div>
      </details>
      <ClientProfileSettings />
    </div>
  )
}
