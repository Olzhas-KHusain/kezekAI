import { useState, type FormEvent } from 'react'
import { CreditCard, ShieldCheck, TriangleAlert } from 'lucide-react'
import { api, issue, useData, type S } from '../../api'
import { ErrorBox, Wait } from '../../components/Common'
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
    <form className="card stack narrow" onSubmit={submit}>
      <h2>
        <CreditCard size={20} /> Freedom Pay
      </h2>
      <p>{t('paySettings.intro')}</p>
      {!p.encryption_ready && (
        <p className="danger">
          <TriangleAlert size={16} /> {t('paySettings.noKey')}
        </p>
      )}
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
        <input
          name="secret"
          type="password"
          autoComplete="new-password"
          maxLength={512}
          placeholder={t(p.secret_set ? 'paySettings.secretSet' : 'paySettings.secretPlaceholder')}
        />
      </label>
      <label>
        <input name="test_mode" type="checkbox" defaultChecked={p.test_mode} />
        {t('paySettings.testMode')}
      </label>
      <div className="row">
        {p.configured ? (
          <span>
            <ShieldCheck size={16} /> {t('paySettings.configured')}
          </span>
        ) : (
          <span>{t('paySettings.notConfigured')}</span>
        )}
      </div>
      <ErrorBox error={error} />
      <button disabled={busy}>{t('paySettings.save')}</button>
      <span role="status">{message}</span>
      <small>{t('paySettings.note')}</small>
    </form>
  )
}
