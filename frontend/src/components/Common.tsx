import {
  AlertCircle,
  Eye,
  EyeOff,
  CalendarDays,
  LoaderCircle,
  Check,
  Moon,
  Sun,
} from 'lucide-react'
import { useState, type InputHTMLAttributes, type ReactNode } from 'react'
import { langOptions, useI18n, type Key } from '../i18n'
import { useTheme } from '../theme'
export function LangSwitch() {
  const { lang, setLang, t } = useI18n()
  return (
    <div className="lang-switch" role="group" aria-label={t('lang.label')}>
      {langOptions.map((o) => (
        <button
          key={o.code}
          type="button"
          aria-pressed={lang === o.code}
          title={o.name}
          onClick={() => setLang(o.code)}
        >
          {o.short}
        </button>
      ))}
    </div>
  )
}
export function ThemeSwitch() {
  const { t } = useI18n()
  const { theme, setTheme } = useTheme()
  const dark = theme === 'dark'
  return (
    <button
      type="button"
      className="theme-switch"
      aria-pressed={dark}
      aria-label={t('theme.toggle')}
      title={t('theme.toggle')}
      onClick={() => setTheme(dark ? 'light' : 'dark')}
    >
      {dark ? <Sun size={16} /> : <Moon size={16} />}
    </button>
  )
}
export function Brand() {
  const { t } = useI18n()
  return (
    <a className="brand" href="/" aria-label={t('meta.title')}>
      <img className="brand-mark" src="/logo.png" alt="" width={36} height={36} />
      kezek<span>AI</span>
    </a>
  )
}
export function ErrorBox({ error, retry }: { error?: string; retry?: () => void }) {
  const { t } = useI18n()
  return error ? (
    <div role="alert">
      <AlertCircle size={18} />
      <span>{error}</span>
      {retry && (
        <button type="button" className="link" onClick={retry}>
          {t('common.retry')}
        </button>
      )}
    </div>
  ) : null
}
export function Wait({ state }: { state: { error?: string; reload: () => void } }) {
  const { t } = useI18n()
  return state.error ? (
    <ErrorBox error={state.error} retry={state.reload} />
  ) : (
    <p role="status" aria-live="polite">
      <LoaderCircle className="spin" size={18} /> {t('common.loading')}
    </p>
  )
}
export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="empty" role="status">
      <CalendarDays aria-hidden="true" />
      {children}
    </div>
  )
}
export function Pill({ status }: { status: string }) {
  const { t } = useI18n()
  const known = ['requested', 'confirmed', 'assigned', 'in_progress', 'completed', 'cancelled']
  const label = known.includes(status) ? t(('status.' + status) as Key) : status
  return <span className={'pill ' + status}>{label}</span>
}
export function PasswordInput(props: InputHTMLAttributes<HTMLInputElement>) {
  const { t } = useI18n()
  const [visible, setVisible] = useState(false)
  const label = t(visible ? 'auth.hidePassword' : 'auth.showPassword')
  return (
    <div className="password-field">
      <input {...props} type={visible ? 'text' : 'password'} />
      <button
        type="button"
        className="password-toggle"
        aria-label={label}
        title={label}
        aria-pressed={visible}
        onClick={() => setVisible(!visible)}
      >
        {visible ? <EyeOff size={18} /> : <Eye size={18} />}
      </button>
    </div>
  )
}
export function Steps({ labels, step }: { labels: string[]; step: number }) {
  return (
    <ol className="steps">
      {labels.map((label, i) => (
        <li
          className={i === step ? 'current' : i < step ? 'done' : ''}
          key={label}
          aria-current={i === step ? 'step' : undefined}
        >
          <i>{i < step ? <Check size={15} /> : i + 1}</i>
          <span>{label}</span>
        </li>
      ))}
    </ol>
  )
}
