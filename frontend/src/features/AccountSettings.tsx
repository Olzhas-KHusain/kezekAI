import { FeedbackForm } from './FeedbackForm'
import { useState, type FormEvent } from 'react'
import { api, issue, useData, type User } from '../api'
import { ErrorBox, PasswordInput } from '../components/Common'
import { useI18n } from '../i18n'
import { ClientProfileSettings } from './customer/ClientProfileSettings'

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
    <>
    <FeedbackForm key={user.id} />
    <details className="card">
      <summary>{t('account.security')}</summary>
      <p>
        {t('account.email')}: {user.email}
      </p>
      <form className="stack" onSubmit={changePassword}>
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
        <ErrorBox error={error} />
        <button disabled={pending}>
          {pending ? t('auth.waiting') : t('account.changePassword')}
        </button>
        <span role="status">{message}</span>
      </form>
      {telegram.data && !telegram.data.subscribed && (
        <p className="hint">{t('account.telegramHint')}</p>
      )}
    </details>
    <ClientProfileSettings />
    </>
  )
}
