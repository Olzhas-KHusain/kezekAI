import { useState, type FormEvent } from 'react'
import { CreditCard, ShieldCheck, TriangleAlert } from 'lucide-react'
import { api, issue, useData, type S } from '../../api'
import { ErrorBox, Wait } from '../../components/Common'

export function PaymentSettings() {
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
      done('Настройки оплаты сохранены')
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
      <p>
        Клиент платит на странице Freedom Pay. Карточные данные на наш сервер не попадают. Секрет
        хранится в базе в зашифрованном виде и никогда не возвращается в интерфейс.
      </p>
      {!p.encryption_ready && (
        <p className="danger">
          <TriangleAlert size={16} /> На сервере не задан ключ шифрования платёжных секретов.
          Сохранение секрета недоступно.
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
          placeholder="Например, 12345"
        />
      </label>
      <label>
        Секретный ключ
        <input
          name="secret"
          type="password"
          autoComplete="new-password"
          maxLength={512}
          placeholder={p.secret_set ? 'Секрет уже сохранён — оставьте пустым' : 'Вставьте секрет из кабинета'}
        />
      </label>
      <label>
        <input name="test_mode" type="checkbox" defaultChecked={p.test_mode} />
        Тестовый режим Freedom Pay
      </label>
      <div className="row">
        {p.configured ? (
          <span>
            <ShieldCheck size={16} /> Подключение настроено
          </span>
        ) : (
          <span>Подключение ещё не настроено</span>
        )}
      </div>
      <ErrorBox error={error} />
      <button disabled={busy}>Сохранить оплату</button>
      <span role="status">{message}</span>
      <small>
        Без Merchant ID и секрета услуги с онлайн-оплатой нельзя записать: сервер честно вернёт
        ошибку вместо неоплаченной брони.
      </small>
    </form>
  )
}
