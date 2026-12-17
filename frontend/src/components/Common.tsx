import {
  AlertCircle,
  Eye,
  EyeOff,
  CalendarDays,
  LoaderCircle,
  Check,
  Moon,
  Sun,
  ChevronRight,
  ArrowLeft,
  Menu,
  X,
  Store,
  UserRound,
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
export function Empty({ children, icon }: { children: ReactNode; icon?: ReactNode }) {
  return (
    <div className="empty" role="status">
      <span className="empty-icon" aria-hidden="true">
        {icon ?? <CalendarDays />}
      </span>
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

export function Breadcrumb({ items }: { items: { label: string; href?: string }[] }) {
  if (!items.length) return null
  return (
    <nav className="breadcrumb" aria-label="Breadcrumb">
      <ol>
        {items.map((item, i) => (
          <li key={i}>
            {i > 0 && <ChevronRight size={14} aria-hidden="true" />}
            {item.href && i < items.length - 1 ? (
              <a href={item.href}>{item.label}</a>
            ) : (
              <span aria-current={i === items.length - 1 ? 'page' : undefined}>{item.label}</span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  )
}

export function ProfileIcon({
  name,
  src,
  kind = 'person',
  size = 'md',
  className = '',
}: {
  name?: string | null
  src?: string | null
  kind?: 'person' | 'business'
  size?: 'xs' | 'sm' | 'md' | 'lg'
  className?: string
}) {
  const initial = (name || '').trim().charAt(0).toUpperCase()
  return (
    <span
      className={`profile-icon ${kind} ${size}${className ? ' ' + className : ''}`}
      aria-hidden="true"
    >
      {src ? (
        <img src={src} alt="" loading="lazy" />
      ) : initial ? (
        initial
      ) : kind === 'business' ? (
        <Store size={16} />
      ) : (
        <UserRound size={16} />
      )}
    </span>
  )
}

export function PageHeader({
  title,
  subtitle,
  icon,
  actions,
}: {
  title: string
  subtitle?: string
  icon?: ReactNode
  actions?: ReactNode
}) {
  return (
    <div className="page-header">
      <div className="page-header-text">
        <div className="page-header-title">
          {icon}
          <h1>{title}</h1>
        </div>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {actions && <div className="page-header-actions row">{actions}</div>}
    </div>
  )
}

export function BackLink({ href, label }: { href: string; label?: string }) {
  const { t } = useI18n()
  return (
    <a className="back-link" href={href}>
      <ArrowLeft size={16} />
      {label ?? t('common.back')}
    </a>
  )
}

export function Skeleton({ lines = 3 }: { lines?: number }) {
  return (
    <div className="skeleton" aria-hidden="true">
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className="skeleton-line" style={{ width: i === lines - 1 ? '60%' : '100%' }} />
      ))}
    </div>
  )
}

export function MobileMenuButton({ open, onClick }: { open: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      className="mobile-menu-btn"
      aria-expanded={open}
      aria-label={open ? 'Close menu' : 'Open menu'}
      onClick={onClick}
    >
      {open ? <X size={20} /> : <Menu size={20} />}
    </button>
  )
}
