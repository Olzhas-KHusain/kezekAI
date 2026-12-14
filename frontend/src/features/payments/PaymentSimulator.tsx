import { useState } from 'react'
import { Check, X } from 'lucide-react'
import { api, issue, type S } from '../../api'
import { ErrorBox } from '../../components/Common'

export function PaymentSimulator({ id }: { id: string }) {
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
        <h1>Тестовый платёж прошёл</h1>
        <p>Это симулятор для автотестов. Настоящие деньги не списывались.</p>
        <a className="button" href="/my-bookings">
          Мои записи
        </a>
      </div>
    )
  if (state === 'failed')
    return (
      <div className="narrow card stack">
        <X size={40} />
        <h1>Тестовый платёж отклонён</h1>
        <p>Запись остаётся неоплаченной до конца удержания слота.</p>
        <a className="button" href="/my-bookings">
          Мои записи
        </a>
      </div>
    )
  return (
    <div className="narrow card stack">
      <h1>Симулятор оплаты</h1>
      <p>
        Так выглядит только тестовый стенд: настоящий клиент уходит на страницу Freedom Pay.
        Никакие карточные данные здесь не вводятся.
      </p>
      <ErrorBox error={error} />
      <div className="row">
        <button disabled={state === 'busy'} onClick={() => finish('success')}>
          Тест: оплатить
        </button>
        <button className="soft" disabled={state === 'busy'} onClick={() => finish('failure')}>
          Тест: отказ
        </button>
      </div>
      <a className="link" href="/my-bookings">
        Вернуться к записям
      </a>
    </div>
  )
}
