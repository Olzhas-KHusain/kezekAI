import { useState } from 'react'
import { ChevronDown, MessageCircle, Send } from 'lucide-react'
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
    <details className="card settings-card">
      <summary className="settings-summary">
        <span className="section-icon" aria-hidden="true">
          <Send size={19} />
        </span>
        <span className="settings-summary-text">
          <strong>{t('notif.telegram')}</strong>
        </span>
        <span className={'status-chip' + (state.data.subscribed ? ' ok' : '')}>
          {state.data.subscribed ? t('notif.enabled') : t('notif.notConnected')}
        </span>
        <ChevronDown className="settings-chevron" size={18} aria-hidden="true" />
      </summary>
      <div className="settings-body stack">
        {!state.data.available ? (
          <p>{t('notif.notConnected')}</p>
        ) : state.data.subscribed ? (
          <p>{t('notif.enabled')}</p>
        ) : (
          <p>{t('notif.telegramHint')}</p>
        )}
        {state.data.available && (
          <div className="settings-controls">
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
            <button className="soft" disabled={busy} onClick={update}>
              {state.data.subscribed ? t('notif.disconnect') : t('notif.connectTelegram')}
            </button>
          </div>
        )}
        {url && !state.data.subscribed && (
          <p className="settings-link-row">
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
      </div>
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
    <details className="card settings-card">
      <summary className="settings-summary">
        <span className="section-icon" aria-hidden="true">
          <MessageCircle size={19} />
        </span>
        <span className="settings-summary-text">
          <strong>{t('notif.whatsapp')}</strong>
        </span>
        <span className={'status-chip' + (state.data.subscribed ? ' ok' : '')}>
          {state.data.subscribed ? t('notif.enabled') : t('notif.notConnected')}
        </span>
        <ChevronDown className="settings-chevron" size={18} aria-hidden="true" />
      </summary>
      <div className="settings-body stack">
        {state.data.subscribed ? (
          <p>{t('notif.enabled')}</p>
        ) : (
          <p>{t('notif.whatsappHint')}</p>
        )}
        <div className="settings-controls">
          <button className="soft" disabled={busy} onClick={update}>
            {state.data.subscribed ? t('notif.disconnect') : t('notif.getLink')}
          </button>
        </div>
        {url && !state.data.subscribed && (
          <p className="settings-link-row">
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
      </div>
    </details>
  )
}

export function NotificationSettings() {
  return (
    <div className="settings-stack stack">
      <Telegram />
      <WhatsApp />
    </div>
  )
}
