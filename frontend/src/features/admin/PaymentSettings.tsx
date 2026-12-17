import { useState, type FormEvent } from 'react'
import { CreditCard, ShieldCheck, TriangleAlert } from 'lucide-react'
import { api, issue, useData, type S } from '../../api'
import { ErrorBox, PasswordInput, Wait } from '../../components/Common'
import { useI18n } from '../../i18n'

export function PaymentSettings() {
  const { t } = useI18n()
  const state = useData<S['PaymentSettings']>('/admin/business/payments')
  const [busy, pending] = useState(false),
    [error, fail] = useState(''),
    [message, done] = useState('')
  const p = state.data
  if (!p) return <Wait state={state} />
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const secret = String(form.get('secret') || '')
    const formElement = e.currentTarget
    pending(true)
    fail('')
    done('')
    try {
      await api('/admin/business/payments', 'PUT', {
        merchant_id: String(form.get('merchant_id')),
        test_mode: form.get('test_mode') === 'on',
        ...(secret ? { secret } : {}),
      })
      state.reload()
      // The secret is write-only; never leave it visible in the form.
      formElement.querySelector<HTMLInputElement>('[name=secret]')!.value = ''
      done(t('paySettings.saved'))
    } catch (e) {
      fail(issue(e))
    } finally {
      pending(false)
    }
  }
  return (
    <form className="card stack payment-form" onSubmit={submit}>
      <div className="payment-head">
        <span className="section-icon" aria-hidden="true">
          <CreditCard size={20} />
        </span>
        <div className="payment-head-text">
          <h2>Freedom Pay</h2>
          <p>{t('paySettings.intro')}</p>
        </div>
        <span className={'status-chip' + (p.configured ? ' ok' : '')}>
          {p.configured && <ShieldCheck size={15} aria-hidden="true" />}
          {p.configured ? t('paySettings.configured') : t('paySettings.notConfigured')}
        </span>
      </div>
      {!p.encryption_ready && (
        <p className="notice notice-warning danger">
          <TriangleAlert size={16} aria-hidden="true" />
          <span>{t('paySettings.noKey')}</span>
        </p>
      )}
      <div className="payment-grid">
        <div className="stack">
          <label>
            Merchant ID
            <input
              name="merchant_id"
              required
              inputMode="numeric"
              pattern="[0-9]+"
              maxLength={64}
              defaultValue={p.merchant_id || ''}
              placeholder={t('paySettings.merchantPlaceholder')}
            />
          </label>
          <label>
            {t('paySettings.secret')}
            <PasswordInput
              name="secret"
              autoComplete="new-password"
              maxLength={512}
              placeholder={t(p.secret_set ? 'paySettings.secretSet' : 'paySettings.secretPlaceholder')}
            />
          </label>
          <label className="check-card">
            <input name="test_mode" type="checkbox" defaultChecked={p.test_mode} />
            <span>{t('paySettings.testMode')}</span>
          </label>
        </div>
        <aside className="payment-side stack">
          <span className="section-icon" aria-hidden="true">
            <ShieldCheck size={18} />
          </span>
          <small>{t('paySettings.note')}</small>
        </aside>
      </div>
      <ErrorBox error={error} />
      <div className="row form-actions">
        <button disabled={busy}>{t('paySettings.save')}</button>
        <span role="status">{message}</span>
      </div>
    </form>
  )
}
