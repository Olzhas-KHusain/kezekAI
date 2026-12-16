import { useEffect, useRef, useState, type FormEvent } from 'react'
import { api, RequestError, type S } from '../../api'
import { Brand, ErrorBox, LangSwitch, ThemeSwitch } from '../../components/Common'
import { useI18n, type Key } from '../../i18n'
import './pricing.css'

type Click = S['PricingClick']
type Lead = S['PricingLead']
const prices = { Starter: '8 000', Business: '15 000', Pro: '35 000' }
const plans = Object.keys(prices) as Click['plan'][]
const intents = ['demo', 'pilot'] as const
const path = '/public/pricing/'
const options = {
  city: ['almaty', 'other'],
  business: ['cleaning', 'other'],
  role: ['owner', 'admin', 'other'],
} as const

function identity(): Pick<S['PricingView'], 'visitor' | 'test'> {
  const params = new URLSearchParams(location.search)
  if (params.get('test') === '1') localStorage.setItem('pricing-test', '1')
  const visitor = localStorage.getItem('pricing-id') || crypto.randomUUID()
  localStorage.setItem('pricing-id', visitor)
  return { visitor, test: localStorage.getItem('pricing-test') === '1' || navigator.webdriver }
}

export function Pricing() {
  const { t } = useI18n()
  const [token] = useState(() => location.hash.match(/^#confirm=([a-f0-9]{64})$/)?.[1])
  const [browser] = useState(identity)
  const view = useRef<Promise<{status: string}>>()
  const sheet = useRef<HTMLDivElement>(null)
  const [closed, close] = useState(false)
  const [choice, choose] = useState<Click>()
  const [busy, lock] = useState(false)
  const [error, fail] = useState<Key>()
  const [message, notify] = useState<Key>()
  const form = useRef<HTMLFormElement>(null)

  function register() {
    return view.current ??= api<{status: string}>(path + 'view', 'POST', browser).then(result => {
      if (result.status === 'inactive') close(true)
      return result
    }).catch(e => {
      view.current = undefined
      throw e
    })
  }
  useEffect(() => {
    if (token) {
      history.replaceState(null, '', location.pathname)
      return
    }
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        observer.unobserve(entry.target)
        const plan = entry.target.getAttribute('data-plan')
        register().then(result => {
          if (result.status === 'ok') return api(path + 'view', 'POST', { ...browser, plan })
        }).catch(() => fail('error.network'))
      }
    })
    sheet.current?.querySelectorAll('[data-plan]').forEach(node => observer.observe(node))
    return () => observer.disconnect()
  }, [])
  useEffect(() => {
    if (choice) form.current?.focus()
  }, [choice])

  async function select(plan: Click['plan'], intent: Click['intent']) {
    lock(true)
    fail(undefined)
    notify(undefined)
    const selected = { ...browser, plan, intent }
    try {
      if ((await register()).status === 'inactive') return
      await api(path + 'click', 'POST', selected)
      choose(selected)
    } catch {
      choose(undefined)
      fail('error.request')
    } finally {
      lock(false)
    }
  }

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    lock(true)
    fail(undefined)
    notify(undefined)
    try {
      if (token) {
        await api(path + 'confirm', 'POST', { token })
        notify('pricing.verified')
      } else if (choice) {
        const data = new FormData(event.currentTarget)
        const lead: Lead = {
          ...choice,
          city: data.get('city') as Lead['city'],
          role: data.get('role') as Lead['role'],
          business: data.get('business') as Lead['business'],
          email: String(data.get('email')).trim(),
          team: Number(data.get('team')),
          consent: data.has('consent'),
        }
        const { status } = await api<{status: 'accepted' | 'unavailable' | 'inactive'}>(
          path + 'leads', 'POST', lead,
        )
        if (status === 'inactive') close(true)
        else notify(`pricing.${status}`)
        choose(undefined)
      }
    } catch (e) {
      fail(token && e instanceof RequestError && e.status === 422 ? 'pricing.expired' : 'error.request')
    } finally {
      lock(false)
    }
  }

  return <>
    <header className="pricing-nav">
      <Brand />
      <div className="row"><a href="/catalog">{t('nav.catalog')}</a><LangSwitch /><ThemeSwitch /></div>
    </header>
    <main className="pricing">
      <h1>{t('pricing.title')}</h1>
      {token ? (
        !message && <form onSubmit={send}><button disabled={busy}>{t('pricing.confirm')}</button></form>
      ) : <>
        <p>{t('pricing.intro')}</p>
        {closed && <p role="status">{t('pricing.inactive')}</p>}
        <div className="price-sheet" ref={sheet}>
          {plans.map(plan => <section key={plan}>
            <h2>{plan}</h2>
            <p>{t(`pricing.${plan}`)}</p>
            <div data-plan={plan}><strong>{prices[plan]} KZT</strong> / {t('pricing.month')}</div>
            {intents.map(intent => <button key={intent} disabled={busy || closed}
              className={intent === 'pilot' ? 'soft' : ''}
              aria-pressed={choice?.plan === plan && choice.intent === intent}
              onClick={() => select(plan, intent)}>{t(`pricing.${intent}`)}</button>)}
          </section>)}
        </div>
        <p>{t('pricing.terms')}</p>
        {choice && <form className="card narrow" ref={form} tabIndex={-1} onSubmit={send}>
          <h2>{t(`pricing.${choice.intent}`)} · {choice.plan}</h2>
          <strong>{prices[choice.plan]} KZT / {t('pricing.month')}</strong>
          {Object.entries(options).map(([name, values]) =>
            <label key={name}>{t(`pricing.${name as keyof typeof options}`)}
              <select required name={name} defaultValue="">
                <option disabled value="">—</option>
                {values.map(value => <option key={value} value={value}>{t(`pricing.${value}`)}</option>)}
              </select>
            </label>)}
          <label>{t('pricing.team')}<input required type="number" name="team" min="1" max="100000" /></label>
          <label>{t('auth.email')}<input required type="email" name="email" autoComplete="email" maxLength={254} /></label>
          <label className="pricing-consent"><input required type="checkbox" name="consent" />{t('pricing.consent')}</label>
          <button disabled={busy}>{t('pricing.send')}</button>
        </form>}
      </>}
      <ErrorBox error={error && t(error)} />
      {message && <p role="status" className="card">{t(message)}</p>}
    </main>
  </>
}
