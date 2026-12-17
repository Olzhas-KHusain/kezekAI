import { useState, type FormEvent } from 'react'
import { ChevronDown, MessageSquareText } from 'lucide-react'
import { api, RequestError, type S } from '../api'
import { ErrorBox } from '../components/Common'
import { useI18n } from '../i18n'

const categories = ['general', 'bug', 'feature', 'usability', 'booking', 'pricing'] as const

export function FeedbackForm() {
  const { t } = useI18n()
  const [category, setCategory] = useState<S['FeedbackInput']['category']>('general')
  const [description, setDescription] = useState('')
  const [pending, setPending] = useState(false)
  const [receipt, setReceipt] = useState('')
  const [error, setError] = useState('')
  const valid = Array.from(description.trim()).length >= 5

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!valid || pending) return
    setPending(true)
    setError('')
    try {
      const body: S['FeedbackInput'] = { category, description: description.trim() }
      const result = await api<S['FeedbackReceipt']>('/feedback', 'POST', body)
      setReceipt(result.id)
      setDescription('')
      setCategory('general')
    } catch (e) {
      const status = e instanceof RequestError ? e.status : 0
      setError(t(status === 429 ? 'feedback.limit' : status === 401 ? 'feedback.login' : 'feedback.error'))
    } finally {
      setPending(false)
    }
  }

  return (
    <details className="card settings-card">
      <summary className="settings-summary">
        <span className="section-icon" aria-hidden="true">
          <MessageSquareText size={19} />
        </span>
        <span className="settings-summary-text">
          <strong>{t('feedback.title')}</strong>
        </span>
        <ChevronDown className="settings-chevron" size={18} aria-hidden="true" />
      </summary>
      <div className="settings-body stack">
        <form className="stack" onSubmit={submit} onChange={() => { setReceipt(''); setError('') }}>
          <label>
            {t('feedback.category')}
            <select value={category} disabled={pending}
              onChange={e => setCategory(e.target.value as S['FeedbackInput']['category'])}>
              {categories.map(key => <option key={key} value={key}>{t(`feedback.${key}`)}</option>)}
            </select>
          </label>
          <p id="feedback-hint">{t('feedback.hint')}</p>
          <label>
            {t('feedback.description')}
            <textarea required rows={4} maxLength={1500} aria-describedby="feedback-hint"
              disabled={pending} value={description} onChange={e => setDescription(e.target.value)} />
          </label>
          <ErrorBox error={error} />
          {receipt && <p role="status" style={{ overflowWrap: 'anywhere' }}>{t('feedback.success', { id: receipt })}</p>}
          <div className="form-actions">
            <button disabled={!valid || pending}>{t(pending ? 'feedback.pending' : 'feedback.send')}</button>
          </div>
        </form>
      </div>
    </details>
  )
}
