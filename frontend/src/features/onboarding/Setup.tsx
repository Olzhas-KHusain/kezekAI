import { useState, type FormEvent } from 'react'
import { ArrowRight } from 'lucide-react'
import { api, issue, useData, week, type S, type Hours } from '../../api'
import { Steps, Brand, Wait, ErrorBox } from '../../components/Common'
import { Credentials } from '../auth/AuthForm'

const names = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
export function Schedule({ value, change }: { value: Hours[]; change: (v: Hours[]) => void }) {
  return (
    <div className="hours">
      {names.map((name, weekday) => {
        const h = value.find((day) => day.weekday === weekday)
        const rest = value.filter((day) => day.weekday !== weekday)
        return (
          <div key={name}>
            <label className="tick">
              <input
                type="checkbox"
                checked={!!h}
                onChange={() => change(h ? rest : [...rest, week()[weekday]])}
              />
              {name}
            </label>
            {h ? (
              <>
                {(['opens_at', 'closes_at'] as const).map((field, i) => (
                  <input
                    key={field}
                    aria-label={name + (i ? ' до' : ' с')}
                    type="time"
                    required
                    value={h[field].slice(0, 5)}
                    onChange={(e) => change([...rest, { ...h, [field]: e.target.value }])}
                  />
                ))}
              </>
            ) : (
              <small>Выходной</small>
            )}
          </div>
        )
      })}
    </div>
  )
}
export function Mode({
  mode,
  set,
  address,
}: {
  mode: S['Business']['mode']
  set: (m: S['Business']['mode']) => void
  address?: string | null
}) {
  return (
    <>
      <label>
        Где оказываете услуги
        <select value={mode} onChange={(e) => set(e.target.value as typeof mode)}>
          <option value="at_business">В заведении</option>
          <option value="at_customer">С выездом к клиенту</option>
        </select>
      </label>
      {mode === 'at_business' && (
        <label>
          Адрес заведения
          <input
            name="address"
            required
            maxLength={500}
            defaultValue={address || ''}
            placeholder="Город, улица и дом"
          />
        </label>
      )}
    </>
  )
}
export const steps = ['Бизнес', 'Услуги', 'Команда']
export function Setup() {
  const options = useData<S['Template'][]>('/public/templates')
  const [choice, choose] = useState<S['Template']>(),
    [mode, setMode] = useState<S['Business']['mode']>('at_business')
  const [hours, setHours] = useState(week()),
    [error, fail] = useState(''),
    [busy, setBusy] = useState(false)
  async function create(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = Object.fromEntries(new FormData(e.currentTarget))
    setBusy(true)
    fail('')
    try {
      await api('/auth/register-owner', 'POST', {
        ...f,
        address: f.address || null,
        mode,
        template: choice?.key,
        business_hours: hours,
      })
      location.replace('/account')
    } catch (e) {
      fail(issue(e))
      setBusy(false)
    }
  }
  return (
    <>
      <header>
        <Brand />
        <a href="/account">Войти</a>
      </header>
      <main className="narrow">
        <Steps labels={steps} step={0} />
        <h1>Ваш бизнес</h1>
        <form className="stack card" onSubmit={create}>
          <h3>С чего начнём?</h3>
          <p>Выберите тип бизнеса. На следующем шаге укажите свои услуги, цены и длительность.</p>
          {options.data ? (
            <div className="row">
              {[...options.data, undefined].map((t) => (
                <button
                  key={t?.key || 'empty'}
                  type="button"
                  aria-pressed={choice === t}
                  className="soft"
                  onClick={() => {
                    choose(t)
                    setMode(t?.mode || 'at_business')
                  }}
                >
                  {t?.name || 'С нуля'}
                </button>
              ))}
            </div>
          ) : (
            <Wait state={options} />
          )}
          <label>
            Название бизнеса
            <input name="business_name" maxLength={160} required />
          </label>
          <label>
            Адрес страницы
            <input
              name="slug"
              pattern="[a-z0-9]+(-[a-z0-9]+)*"
              required
              maxLength={100}
              placeholder="arman-studio"
            />
            <small>/book/… · Строчные латинские буквы, цифры и дефис</small>
          </label>
          <Mode mode={mode} set={setMode} />
          <h3>Рабочие часы · Алматы</h3>
          <Schedule value={hours} change={setHours} />
          <h3>Аккаунт владельца</h3>
          <Credentials register />
          <ErrorBox error={error} />
          <button disabled={busy}>
            Перейти к услугам <ArrowRight size={17} />
          </button>
        </form>
      </main>
    </>
  )
}
