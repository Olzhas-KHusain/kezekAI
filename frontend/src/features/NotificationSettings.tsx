import { useState } from 'react'
import { api, issue, useData } from '../api'
import { ErrorBox } from '../components/Common'

type Preferences = { available: boolean; subscribed: boolean }

function Telegram() {
  const state = useData<Preferences>('/notifications/telegram')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [url, setUrl] = useState('')
  if (!state.data) return null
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
      <summary>Уведомления Telegram</summary>
      {!state.data.available ? (
        <p>Telegram ещё не подключён.</p>
      ) : state.data.subscribed ? (
        <p>Уведомления о записях включены.</p>
      ) : (
        <p>
          Чтобы получать сообщения о записях и напоминания, нажмите «Подключить
          Telegram» и нажмите «Старт» в боте.
        </p>
      )}
      {state.data.available && (
        <button className="soft" disabled={busy} onClick={update}>
          {state.data.subscribed
            ? 'Отключить уведомления'
            : 'Подключить Telegram'}
        </button>
      )}
      {url && !state.data.subscribed && (
        <p>
          <a href={url} target="_blank" rel="noreferrer">
            Открыть Telegram и нажать «Старт»
          </a>
          {' · '}
          <button className="link" onClick={state.reload}>
            Проверить подключение
          </button>
        </p>
      )}
      <ErrorBox error={error} />
    </details>
  )
}

function WhatsApp() {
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
      <summary>Уведомления WhatsApp</summary>
      {state.data.subscribed ? (
        <p>Уведомления о записях включены.</p>
      ) : (
        <p>
          Чтобы получать сообщения о записях и напоминания, подтвердите согласие
          со своего номера WhatsApp.
        </p>
      )}
      <button className="soft" disabled={busy} onClick={update}>
        {state.data.subscribed
          ? 'Отключить уведомления'
          : 'Получить ссылку для подключения'}
      </button>
      {url && !state.data.subscribed && (
        <p>
          <a href={url} target="_blank" rel="noreferrer">
            Открыть WhatsApp и отправить код
          </a>
          {' · '}
          <button className="link" onClick={state.reload}>
            Проверить подключение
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
