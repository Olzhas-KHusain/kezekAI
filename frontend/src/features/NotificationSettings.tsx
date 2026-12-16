import { useState } from 'react'
import { api, issue, useData } from '../api'
import { ErrorBox } from '../components/Common'
import { useI18n, type Lang } from '../i18n'

type Preferences = { available: boolean; subscribed: boolean }
type TelegramPreferences = Preferences & { language: Lang }

const LANGUAGES: { value: Lang; label: string }[] = [
  { value: 'ru', label: 'Русский' },
  { value: 'kk', label: 'Қазақша' },
  { value: 'en', label: 'English' },
]

function Telegram() {
  const { t } = useI18n()
  const state = useData<TelegramPreferences>('/notifications/telegram')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [url, setUrl] = useState('')
  const [chosen, setChosen] = useState<Lang | null>(null)
  if (!state.data) return null
  const language = chosen ?? state.data.language
  async function changeLanguage(next: Lang) {
    setBusy(true)
    setError('')
    setChosen(next)
    try {
      await api('/notifications/telegram/language', 'POST', { language: next })
      state.reload()
    } catch (e) {
      setError(issue(e))
      setChosen(null)
    } finally {
      setBusy(false)
    }
  }
  async function update() {
    setBusy(true)
    setError('')
    try {
      if (state.data?.subscribed) {
        await api('/notifications/telegram/unsubscribe', 'POST')
        setUrl('')
      } else {
        const result = await api<{ url: string }>(
          '/notifications/telegram/link',
          'POST',
          { language },
        )
        setUrl(result.url)
      }
      state.reload()
    } catch (e) {
      setError(issue(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <details className="card">
      <summary>{t('notif.telegram')}</summary>
      {!state.data.available ? (
        <p>{t('notif.notConnected')}</p>
      ) : state.data.subscribed ? (
        <p>{t('notif.enabled')}</p>
      ) : (
        <p>{t('notif.telegramHint')}</p>
      )}
      {state.data.available && (
        <label>
          <span>{t('notif.language')}</span>
          <select
            value={language}
            disabled={busy}
            onChange={(e) => changeLanguage(e.target.value as Lang)}
          >
            {LANGUAGES.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
      )}
      {state.data.available && (
        <button className="soft" disabled={busy} onClick={update}>
          {state.data.subscribed ? t('notif.disconnect') : t('notif.connectTelegram')}
        </button>
      )}
      {url && !state.data.subscribed && (
        <p>
          <a href={url} target="_blank" rel="noreferrer">
            {t('notif.openTelegram')}
          </a>
          {' · '}
          <button className="link" onClick={state.reload}>
            {t('notif.check')}
          </button>
        </p>
      )}
      <ErrorBox error={error} />
    </details>
  )
}

function WhatsApp() {
  const { t } = useI18n()
  const state = useData<Preferences>('/notifications/whatsapp')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [url, setUrl] = useState('')
  if (!state.data?.available) return null
  async function update() {
    setBusy(true)
    setError('')
    try {
      if (state.data?.subscribed) {
        await api('/notifications/whatsapp/unsubscribe', 'POST')
        setUrl('')
      } else {
        const result = await api<{ url: string }>(
          '/notifications/whatsapp/link',
          'POST',
        )
        setUrl(result.url)
      }
      state.reload()
    } catch (e) {
      setError(issue(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <details className="card">
      <summary>{t('notif.whatsapp')}</summary>
      {state.data.subscribed ? (
        <p>{t('notif.enabled')}</p>
      ) : (
        <p>{t('notif.whatsappHint')}</p>
      )}
      <button className="soft" disabled={busy} onClick={update}>
        {state.data.subscribed ? t('notif.disconnect') : t('notif.getLink')}
      </button>
      {url && !state.data.subscribed && (
        <p>
          <a href={url} target="_blank" rel="noreferrer">
            {t('notif.openWhatsapp')}
          </a>
          {' · '}
          <button className="link" onClick={state.reload}>
            {t('notif.check')}
          </button>
        </p>
      )}
      <ErrorBox error={error} />
    </details>
  )
}

export function NotificationSettings() {
  return (
    <>
      <Telegram />
      <WhatsApp />
    </>
  )
}
