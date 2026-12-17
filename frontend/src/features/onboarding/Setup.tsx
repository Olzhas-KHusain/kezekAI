import { useState, type FormEvent } from 'react'
import { ArrowRight } from 'lucide-react'
import { api, issue, useData, week, type S, type Hours } from '../../api'
import { Steps, Brand, Wait, ErrorBox, LangSwitch, ThemeSwitch } from '../../components/Common'
import { useI18n, type Key } from '../../i18n'
import { Credentials } from '../auth/AuthForm'

const dayKeys: Key[] = [
  'weekday.0',
  'weekday.1',
  'weekday.2',
  'weekday.3',
  'weekday.4',
  'weekday.5',
  'weekday.6',
]
export function Schedule({ value, change }: { value: Hours[]; change: (v: Hours[]) => void }) {
  const { t } = useI18n()
  return (
    <div className="hours">
      {dayKeys.map((key, weekday) => {
        const name = t(key)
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
                    aria-label={t(i ? 'schedule.to' : 'schedule.from', { day: name })}
                    type="time"
                    required
                    value={h[field].slice(0, 5)}
                    onChange={(e) => change([...rest, { ...h, [field]: e.target.value }])}
                  />
                ))}
              </>
            ) : (
              <small>{t('schedule.dayOff')}</small>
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
  const { t } = useI18n()
  return (
    <>
      <label>
        {t('setup.where')}
        <select value={mode} onChange={(e) => set(e.target.value as typeof mode)}>
          <option value="at_business">{t('setup.atBusiness')}</option>
          <option value="at_customer">{t('setup.atCustomer')}</option>
        </select>
      </label>
      {mode === 'at_business' && (
        <label>
          {t('setup.address')}
          <input
            name="address"
            required
            maxLength={500}
            autoComplete="street-address"
            defaultValue={address || ''}
            placeholder={t('setup.addressPlaceholder')}
          />
        </label>
      )}
    </>
  )
}
export const stepKeys = ['step.business', 'step.services', 'step.team'] as const
export function Setup() {
  const { t } = useI18n()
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
        <div className="row">
          <LangSwitch />
          <ThemeSwitch />
          <a href="/account">{t('nav.login')}</a>
        </div>
      </header>
      <main className="narrow">
        <Steps labels={stepKeys.map((k) => t(k))} step={0} />
        <h1>{t('setup.title')}</h1>
        <form className="stack card" onSubmit={create}>
          <h3>{t('setup.startQuestion')}</h3>
          <p>{t('setup.startHint')}</p>
          {options.data ? (
            <div className="row">
              {[...options.data, undefined].map((tpl) => (
                <button
                  key={tpl?.key || 'empty'}
                  type="button"
                  aria-pressed={choice === tpl}
                  className="soft"
                  onClick={() => {
                    choose(tpl)
                    setMode(tpl?.mode || 'at_business')
                  }}
                >
                  {tpl?.name || t('setup.fromScratch')}
                </button>
              ))}
            </div>
          ) : (
            <Wait state={options} />
          )}
          <label>
            {t('setup.businessName')}
            <input name="business_name" maxLength={160} autoComplete="organization" required />
          </label>
          <label>
            {t('setup.slug')}
            <input
              name="slug"
              pattern="[a-z0-9]+(-[a-z0-9]+)*"
              required
              maxLength={100}
              autoComplete="off"
              autoCapitalize="none"
              spellCheck={false}
              placeholder="arman-studio"
            />
            <small>{t('setup.slugHint')}</small>
          </label>
          <Mode mode={mode} set={setMode} />
          <h3>{t('setup.hours')}</h3>
          <Schedule value={hours} change={setHours} />
          <h3>{t('setup.ownerAccount')}</h3>
          <Credentials register />
          <ErrorBox error={error} />
          <button disabled={busy}>
            {t('setup.toServices')} <ArrowRight size={17} />
          </button>
        </form>
      </main>
    </>
  )
}
