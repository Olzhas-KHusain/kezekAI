import { useEffect, useRef, useState, type FormEvent } from 'react'
import { RefreshCw, Search, Send, MessageCircleX } from 'lucide-react'
import { api, issue, time, useData, type S, type User } from '../../api'
import { Empty, ErrorBox, Wait, Breadcrumb } from '../../components/Common'
import { useI18n } from '../../i18n'

type Conversation = S['ChatConversation']
type ChatMessage = S['ChatMessage']
type ChatUser = S['ChatUser']

export function ChatPage({ user }: { user: User }) {
  const { t } = useI18n()
  const conversations = useData<Conversation[]>('/chat/conversations')
  const [selected, setSelected] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatMessage[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [searching, setSearching] = useState(false)
  const [query, setQuery] = useState('')
  const [found, setFound] = useState<ChatUser[] | null>(null)
  const [body, setBody] = useState('')
  const bottom = useRef<HTMLDivElement>(null)

  async function loadMessages(id: string) {
    try {
      const data = await api<ChatMessage[]>('/chat/conversations/' + id + '/messages')
      setMessages(data)
      conversations.reload()
    } catch (e) {
      setError(issue(e))
    }
  }

  async function startChat(userId: string) {
    setBusy(true)
    setError('')
    try {
      const conversation = await api<Conversation>('/chat/conversations', 'POST', {
        user_id: userId,
      })
      setSelected(conversation.id)
      setFound(null)
      setQuery('')
      conversations.reload()
      await loadMessages(conversation.id)
    } catch (e) {
      setError(issue(e))
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    const userId = new URLSearchParams(location.search).get('user')
    if (userId) startChat(userId)
    // Open a chat from a link once on mount.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (!selected && conversations.data?.length) setSelected(conversations.data[0].id)
  }, [conversations.data, selected])

  useEffect(() => {
    if (!selected) {
      setMessages(null)
      return
    }
    loadMessages(selected)
    const timer = setInterval(() => loadMessages(selected), 5000)
    return () => clearInterval(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected])

  useEffect(() => {
    const timer = setInterval(() => conversations.reload(), 6000)
    return () => clearInterval(timer)
  }, [conversations.reload])

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: 'nearest' })
  }, [messages])

  async function search(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setError('')
    if (query.trim().length < 2) {
      setFound([])
      return
    }
    setSearching(true)
    try {
      setFound(
        await api<ChatUser[]>('/chat/users?q=' + encodeURIComponent(query.trim())),
      )
    } catch (err) {
      setError(issue(err))
    } finally {
      setSearching(false)
    }
  }

  async function send(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!selected || !body.trim() || busy) return
    setBusy(true)
    setError('')
    try {
      await api<ChatMessage>('/chat/conversations/' + selected + '/messages', 'POST', {
        body,
      })
      setBody('')
      await loadMessages(selected)
    } catch (err) {
      setError(issue(err))
    } finally {
      setBusy(false)
    }
  }

  const active = conversations.data?.find((c) => c.id === selected)
  return (
    <div className="stack">
      <Breadcrumb items={[{ label: t('nav.catalog'), href: '/' }, { label: t('chat.title') }]} />
      <div className="spread">
        <h1>{t('chat.title')}</h1>
        <button
          className="link"
          onClick={() => {
            conversations.reload()
            if (selected) loadMessages(selected)
          }}
        >
          <RefreshCw size={16} />
          {t('common.refresh')}
        </button>
      </div>
      <ErrorBox error={error} />
      <div className="chat-layout">
        <aside className="card stack chat-sidebar">
          <form className="row chat-search" onSubmit={search}>
            <input
              aria-label={t('chat.searchPlaceholder')}
              placeholder={t('chat.searchPlaceholder')}
              value={query}
              maxLength={100}
              onChange={(e) => setQuery(e.target.value)}
            />
            <button className="soft" disabled={searching} aria-label={t('chat.search')}>
              <Search size={16} />
            </button>
          </form>
          {found !== null && (
            <div className="stack chat-found">
              {found.length === 0 ? (
                <p className="hint">{t('chat.noUsers')}</p>
              ) : (
                found.map((u) => (
                  <button
                    key={u.id}
                    className="link chat-person"
                    disabled={busy}
                    onClick={() => startChat(u.id)}
                  >
                    {u.name}
                  </button>
                ))
              )}
            </div>
          )}
          <h3>{t('chat.conversations')}</h3>
          {!conversations.data ? (
            <Wait state={conversations} />
          ) : !conversations.data.length ? (
            <Empty icon={<MessageCircleX />}>{t('chat.empty')}</Empty>
          ) : (
            <div className="stack chat-list">
              {conversations.data.map((c) => (
                <button
                  key={c.id}
                  className={'chat-item' + (c.id === selected ? ' active' : '')}
                  onClick={() => setSelected(c.id)}
                >
                  <span className="spread">
                    <strong>{c.user.name}</strong>
                    {c.unread_count > 0 && (
                      <span className="chat-unread">{c.unread_count}</span>
                    )}
                  </span>
                  {c.last_message && <span className="chat-preview">{c.last_message}</span>}
                  {c.last_message_at && (
                    <span className="chat-meta">
                      {time(c.last_message_at)}
                    </span>
                  )}
                </button>
              ))}
            </div>
          )}
        </aside>
        <section className="card stack chat-thread">
          {!active ? (
            <Empty icon={<MessageCircleX />}>
              <span>{t('chat.select')}</span>
            </Empty>
          ) : (
            <>
              <div className="spread">
                <h3>{active.user.name}</h3>
                <a className="link" href={'/client/' + active.user.id}>
                  {t('clientProfile.viewProfile')}
                </a>
              </div>
              <div className="chat-messages">
                {messages === null ? (
                  <p role="status">{t('common.loading')}</p>
                ) : messages.length === 0 ? (
                  <p className="hint">{t('chat.select')}</p>
                ) : (
                  messages.map((m) => (
                    <div
                      key={m.id}
                      className={'chat-bubble' + (m.sender_id === user.id ? ' mine' : '')}
                    >
                      <p>{m.body}</p>
                      <span className="chat-meta">{time(m.created_at)}</span>
                    </div>
                  ))
                )}
                <div ref={bottom} />
              </div>
              <form className="row chat-compose" onSubmit={send}>
                <input
                  aria-label={t('chat.placeholder')}
                  placeholder={t('chat.placeholder')}
                  value={body}
                  maxLength={4000}
                  onChange={(e) => setBody(e.target.value)}
                />
                <button disabled={busy || !body.trim()} aria-label={t('chat.send')}>
                  <Send size={16} />
                </button>
              </form>
            </>
          )}
        </section>
      </div>
    </div>
  )
}
