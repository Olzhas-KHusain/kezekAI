import { useState, type FormEvent } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import { api, issue, money, type S, type Service } from '../../api'
import { Empty, ErrorBox } from '../../components/Common'

function Price({ value, prefix = '' }: { value?: S['AddonInput']; prefix?: string }) {
  return (
    <div className="fields">
      <label>
        Название
        <input name={prefix + 'name'} maxLength={160} required defaultValue={value?.name} />
      </label>
      <label>
        Цена, ₸
        <input
          name={prefix + 'price_kzt'}
          type="number"
          min={0}
          required
          defaultValue={value?.price_kzt}
        />
      </label>
      <label>
        {prefix ? "Дополнительные минуты (0 — без увеличения времени)" : "Минуты"}
        <input
          name={prefix + 'duration_minutes'}
          type="number"
          min={prefix ? 0 : 1}
          max={1440}
          required
          defaultValue={value?.duration_minutes ?? (prefix ? 0 : undefined)}
        />
      </label>
    </div>
  )
}
function Editor({ item, close }: { item?: Service; close: (saved: boolean) => void }) {
  const [extras, add] = useState(
    (item?.addons || []).map((x) => ({ key: x.id, value: x as S['AddonInput'] | undefined })),
  )
  const [busy, set] = useState(false),
    [error, fail] = useState('')
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = new FormData(e.currentTarget)
    const line = (p = '') => ({
      name: String(f.get(p + 'name')),
      price_kzt: Number(f.get(p + 'price_kzt')),
      duration_minutes: Number(f.get(p + 'duration_minutes')),
    })
    const payload: S['ServiceInput'] = {
      ...line(),
      description: String(f.get('description')),
      buffer_minutes: Number(f.get('buffer')),
      payment_mode: String(f.get('payment_mode') || 'none') as 'none' | 'full' | 'deposit',
      ...(f.get('payment_mode') === 'deposit'
        ? { deposit_kzt: Number(f.get('deposit_kzt')) }
        : { deposit_kzt: null }),
      addons: extras.map((x) => line(x.key)),
    }
    set(true)
    try {
      await api('/admin/services' + (item ? '/' + item.id : ''), item ? 'PUT' : 'POST', payload)
      close(true)
    } catch (e) {
      fail(issue(e))
      set(false)
    }
  }
  return (
    <form onSubmit={submit} className="card stack">
      <h3>{item ? 'Изменить услугу' : 'Новая услуга'}</h3>
      <Price value={item} />
      <label>
        Описание
        <input name="description" defaultValue={item?.description || ''} maxLength={4000} />
      </label>
      <label>
        Перерыв после услуги, мин
        <input
          name="buffer"
          required
          type="number"
          min="0"
          max="1440"
          defaultValue={item?.buffer_minutes || 0}
        />
      </label>
      <label>
        Онлайн-оплата
        <select name="payment_mode" defaultValue={item?.payment_mode || 'none'}>
          <option value="none">Без онлайн-оплаты</option>
          <option value="full">Полная оплата онлайн</option>
          <option value="deposit">Предоплата</option>
        </select>
      </label>
      <label>
        Предоплата, ₸ (только для режима предоплаты)
        <input
          name="deposit_kzt"
          type="number"
          min="1"
          defaultValue={item?.deposit_kzt || ''}
          placeholder="Например, 3000"
        />
      </label>
      {extras.map((x, i) => (
        <fieldset className="stack" key={x.key}>
          <legend>Дополнение {i + 1}</legend>
          <Price prefix={x.key} value={x.value} />
          <button type="button" className="link" onClick={() => add(extras.filter((y) => y !== x))}>
            <Trash2 size={16} />
            Удалить дополнение
          </button>
        </fieldset>
      ))}
      <button
        className="soft"
        type="button"
        onClick={() => add([...extras, { key: crypto.randomUUID(), value: undefined }])}
      >
        <Plus size={17} />
        Добавить дополнение
      </button>
      <ErrorBox error={error} />
      <div className="row">
        <button disabled={busy}>Сохранить услугу</button>
        <button type="button" className="link" onClick={() => close(false)}>
          Отмена
        </button>
      </div>
    </form>
  )
}
export function Services({ items, refresh }: { items: Service[]; refresh: () => void }) {
  const [edit, set] = useState<Service | 'new'>()
  if (edit)
    return (
      <Editor
        item={edit === 'new' ? undefined : edit}
        close={(saved) => {
          if (saved) refresh()
          set(undefined)
        }}
      />
    )
  return (
    <section className="stack">
      <div>
        <button onClick={() => set('new')}>
          <Plus size={16} />
          Добавить услугу
        </button>
      </div>
      {!items.length && <Empty>Добавьте первую услугу, чтобы открыть запись</Empty>}
      {items.map((s) => (
        <article className="card spread" key={s.id}>
          <div>
            <h3>{s.name}</h3>
            <p>
              {s.duration_minutes} мин · Перерыв {s.buffer_minutes} мин
            </p>
            <p>
              {s.payment_mode === 'full'
                ? 'Полная оплата онлайн'
                : s.payment_mode === 'deposit'
                  ? 'Предоплата ' + money(s.deposit_kzt || 0)
                  : 'Оплата на месте'}
            </p>
            {s.addons.map((a) => (
              <p key={a.id}>
                + {a.name} · {a.duration_minutes} мин · {money(a.price_kzt)}
              </p>
            ))}
          </div>
          <strong>{money(s.price_kzt)}</strong>
          <button className="soft" onClick={() => set(s)}>
            Изменить
          </button>
        </article>
      ))}
    </section>
  )
}
