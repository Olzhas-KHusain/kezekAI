import { useState } from 'react'
import { Check, X } from 'lucide-react'
import { api, issue, type S } from '../../api'
import { ErrorBox } from '../../components/Common'
import { useI18n } from '../../i18n'

export function PaymentSimulator({ id }: { id: string }) {
  const { t } = useI18n()
  const [state, set] = useState<'idle' | 'busy' | 'success' | 'failed' | 'error'>('idle'),
    [error, fail] = useState('')
  async function finish(result: 'success' | 'failure') {
    set('busy')
    fail('')
    try {
      const done = await api<S['PaymentSimulation']>(
        '/payments/' + id + '/simulate',
        'POST',
        { result },
      )
      set(done.payment_status === 'paid' ? 'success' : 'failed')
    } catch (e) {
      fail(issue(e))
      set('error')
    }
  }
  if (state === 'success')
    return (
      <div className="narrow card stack success">
        <Check size={40} />
        <h1>{t('sim.successTitle')}</h1>
        <p>{t('sim.successText')}</p>
        <a className="button" href="/my-bookings">
          {t('nav.myBookings')}
        </a>
      </div>
    )
  if (state === 'failed')
    return (
      <div className="narrow card stack">
        <X size={40} />
        <h1>{t('sim.failedTitle')}</h1>
        <p>{t('sim.failedText')}</p>
        <a className="button" href="/my-bookings">
          {t('nav.myBookings')}
        </a>
      </div>
    )
  return (
    <div className="narrow card stack">
      <h1>{t('sim.title')}</h1>
      <p>{t('sim.intro')}</p>
      <ErrorBox error={error} />
      <div className="row">
        <button disabled={state === 'busy'} onClick={() => finish('success')}>
          {t('sim.pay')}
        </button>
        <button className="soft" disabled={state === 'busy'} onClick={() => finish('failure')}>
          {t('sim.decline')}
        </button>
      </div>
      <a className="link" href="/my-bookings">
        {t('sim.back')}
      </a>
    </div>
  )
}
