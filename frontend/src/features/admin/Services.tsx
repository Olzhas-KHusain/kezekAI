import { useState, type FormEvent } from 'react'
import { Plus, Trash2, Scissors } from 'lucide-react'
import { api, issue, money, type S, type Service } from '../../api'
import { Empty, ErrorBox } from '../../components/Common'
import { useI18n } from '../../i18n'

function Price({ value, prefix = '' }: { value?: S['AddonInput']; prefix?: string }) {
  const { t } = useI18n()
  return (
    <div className="fields">
      <label>
        {t('services.name')}
        <input name={prefix + 'name'} maxLength={160} autoComplete="off" required defaultValue={value?.name} />
      </label>
      <label>
        {t('services.price')}
        <input
          name={prefix + 'price_kzt'}
          type="number"
          inputMode="numeric"
          min={0}
          required
          defaultValue={value?.price_kzt}
        />
      </label>
      <label>
        {t(prefix ? 'services.addonMinutes' : 'services.minutes')}
        <input
          name={prefix + 'duration_minutes'}
          type="number"
          inputMode="numeric"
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
  const { t } = useI18n()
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
      <h3>{t(item ? 'services.editTitle' : 'services.newTitle')}</h3>
      <Price value={item} />
      <label>
        {t('services.description')}
        <input name="description" defaultValue={item?.description || ''} maxLength={4000} />
      </label>
      <label>
        {t('services.buffer')}
        <input
          name="buffer"
          required
          type="number"
          inputMode="numeric"
          min="0"
          max="1440"
          defaultValue={item?.buffer_minutes || 0}
        />
      </label>
      <label>
        {t('services.payment')}
        <select name="payment_mode" defaultValue={item?.payment_mode || 'none'}>
          <option value="none">{t('services.paymentNone')}</option>
          <option value="full">{t('services.paymentFull')}</option>
          <option value="deposit">{t('services.paymentDeposit')}</option>
        </select>
      </label>
      <label>
        {t('services.deposit')}
        <input
          name="deposit_kzt"
          type="number"
          inputMode="numeric"
          min="1"
          defaultValue={item?.deposit_kzt || ''}
          placeholder={t('services.depositPlaceholder')}
        />
      </label>
      {extras.map((x, i) => (
        <fieldset className="stack" key={x.key}>
          <legend>{t('services.addonLegend', { n: i + 1 })}</legend>
          <Price prefix={x.key} value={x.value} />
          <button type="button" className="link" onClick={() => add(extras.filter((y) => y !== x))}>
            <Trash2 size={16} />
            {t('services.removeAddon')}
          </button>
        </fieldset>
      ))}
      <button
        className="soft"
        type="button"
        onClick={() => add([...extras, { key: crypto.randomUUID(), value: undefined }])}
      >
        <Plus size={17} />
        {t('services.addAddon')}
      </button>
      <ErrorBox error={error} />
      <div className="row">
        <button disabled={busy}>{t('services.save')}</button>
        <button type="button" className="link" onClick={() => close(false)}>
          {t('common.cancel')}
        </button>
      </div>
    </form>
  )
}
export function Services({ items, refresh }: { items: Service[]; refresh: () => void }) {
  const { t } = useI18n()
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
          {t('services.add')}
        </button>
      </div>
      {!items.length && <Empty icon={<Scissors />}>{t('services.empty')}</Empty>}
      {items.map((s) => (
        <article className="card spread" key={s.id}>
          <div>
            <h3>{s.name}</h3>
            <p>{t('services.meta', { duration: s.duration_minutes, buffer: s.buffer_minutes })}</p>
            <p>
              {s.payment_mode === 'full'
                ? t('services.paymentFull')
                : s.payment_mode === 'deposit'
                  ? t('services.depositAmount', { amount: money(s.deposit_kzt || 0) })
                  : t('services.paymentOnsite')}
            </p>
            {s.addons.map((a) => (
              <p key={a.id}>
                + {a.name} · {t('common.min', { n: a.duration_minutes })} · {money(a.price_kzt)}
              </p>
            ))}
          </div>
          <strong>{money(s.price_kzt)}</strong>
          <button className="soft" onClick={() => set(s)}>
            {t('services.edit')}
          </button>
        </article>
      ))}
    </section>
  )
}
