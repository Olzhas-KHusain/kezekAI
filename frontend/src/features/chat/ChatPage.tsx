import { Fragment, useEffect, useRef, useState, type FormEvent } from 'react'
import { RefreshCw, Search, Send, MessageCircleX } from 'lucide-react'
import { api, issue, time, dateText, localDay, useData, type S, type User } from '../../api'
import { Empty, ErrorBox, Wait, Breadcrumb, PageHeader } from '../../components/Common'
import { useI18n } from '../../i18n'

type Conversation = S['ChatConversation']
type ChatMessage = S['ChatMessage']
type ChatUser = S['ChatUser']

function initials(name: string) {
  return (
    name
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((word) => word[0]?.toUpperCase() || '')
      .join('') || '?'
  )
}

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
    <div className="stack chat-page">
      <Breadcrumb items={[{ label: t('nav.catalog'), href: '/' }, { label: t('chat.title') }]} />
      <PageHeader
        title={t('chat.title')}
        actions={
          <button
            className="soft"
            onClick={() => {
              conversations.reload()
              if (selected) loadMessages(selected)
            }}
          >
            <RefreshCw size={16} />
            {t('common.refresh')}
          </button>
        }
      />
      <ErrorBox error={error} />
      <div className="chat-shell">
        <aside className="chat-sidebar">
          <form className="chat-search" onSubmit={search}>
            <div className="chat-search-field">
              <Search size={16} aria-hidden="true" />
              <input
                aria-label={t('chat.searchPlaceholder')}
                placeholder={t('chat.searchPlaceholder')}
                value={query}
                maxLength={100}
                onChange={(e) => setQuery(e.target.value)}
              />
            </div>
            <button className="soft chat-search-btn" disabled={searching} aria-label={t('chat.search')}>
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
                    type="button"
                    className="chat-person"
                    disabled={busy}
                    onClick={() => startChat(u.id)}
                  >
                    <span className="chat-avatar small" aria-hidden="true">
                      {initials(u.name)}
                    </span>
                    <span>{u.name}</span>
                  </button>
                ))
              )}
            </div>
          )}
          <div className="chat-sidebar-head">
            <h3>{t('chat.conversations')}</h3>
            {!!conversations.data?.length && (
              <span className="count-badge">{conversations.data.length}</span>
            )}
          </div>
          {!conversations.data ? (
            <Wait state={conversations} />
          ) : !conversations.data.length ? (
            <Empty icon={<MessageCircleX />}>{t('chat.empty')}</Empty>
          ) : (
            <div className="chat-list">
              {conversations.data.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  aria-pressed={c.id === selected}
                  className={'chat-item' + (c.id === selected ? ' active' : '')}
                  onClick={() => setSelected(c.id)}
                >
                  <span className="chat-avatar" aria-hidden="true">
                    {initials(c.user.name)}
                  </span>
                  <span className="chat-item-body">
                    <span className="chat-item-top">
                      <strong>{c.user.name}</strong>
                      {c.last_message_at && (
                        <span className="chat-meta">{time(c.last_message_at)}</span>
                      )}
                    </span>
                    {(c.last_message || c.unread_count > 0) && (
                      <span className="chat-item-bottom">
                        {c.last_message && (
                          <span className="chat-preview">{c.last_message}</span>
                        )}
                        {c.unread_count > 0 && (
                          <span className="chat-unread">{c.unread_count}</span>
                        )}
                      </span>
                    )}
                  </span>
                </button>
              ))}
            </div>
          )}
        </aside>
        <section className="chat-thread">
          {!active ? (
            <div className="chat-empty">
              <Empty icon={<MessageCircleX />}>
                <span>{t('chat.select')}</span>
              </Empty>
            </div>
          ) : (
            <>
              <div className="chat-thread-head">
                <span className="chat-avatar" aria-hidden="true">
                  {initials(active.user.name)}
                </span>
                <h3>{active.user.name}</h3>
                <a className="link chat-profile-link" href={'/client/' + active.user.id}>
                  {t('clientProfile.viewProfile')}
                </a>
              </div>
              <div className="chat-messages">
                {messages === null ? (
                  <p role="status" className="chat-status">
                    {t('common.loading')}
                  </p>
                ) : messages.length === 0 ? (
                  <p className="hint chat-status">{t('chat.select')}</p>
                ) : (
                  messages.map((m, i) => {
                    const prev = i > 0 ? messages[i - 1] : null
                    const showDay =
                      !prev ||
                      localDay(new Date(prev.created_at)) !== localDay(new Date(m.created_at))
                    return (
                      <Fragment key={m.id}>
                        {showDay && (
                          <div className="chat-day">
                            <span>{dateText(m.created_at)}</span>
                          </div>
                        )}
                        <div
                          className={'chat-bubble' + (m.sender_id === user.id ? ' mine' : '')}
                        >
                          <p>{m.body}</p>
                          <span className="chat-meta">{time(m.created_at)}</span>
                        </div>
                      </Fragment>
                    )
                  })
                )}
                <div ref={bottom} />
              </div>
              <form className="chat-compose" onSubmit={send}>
                <input
                  aria-label={t('chat.placeholder')}
                  placeholder={t('chat.placeholder')}
                  value={body}
                  maxLength={4000}
                  onChange={(e) => setBody(e.target.value)}
                />
                <button disabled={busy || !body.trim()} aria-label={t('chat.send')}>
                  <Send size={17} />
                </button>
              </form>
            </>
          )}
        </section>
      </div>
    </div>
  )
}
