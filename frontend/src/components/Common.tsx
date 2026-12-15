import { AlertCircle, CalendarDays, LoaderCircle, Check } from 'lucide-react'
import type { ReactNode } from 'react'
export function Brand() {
  return (
    <a className="brand" href="/" aria-label="KezekAI — главная">
      <img className="brand-mark" src="/logo.png" alt="" width={36} height={36} />
      kezek<span>AI</span>
    </a>
  )
}
export function ErrorBox({ error, retry }: { error?: string; retry?: () => void }) {
  return error ? (
    <div role="alert">
      <AlertCircle size={18} />
      <span>{error}</span>
      {retry && (
        <button type="button" className="link" onClick={retry}>
          Повторить
        </button>
      )}
    </div>
  ) : null
}
export function Wait({ state }: { state: { error?: string; reload: () => void } }) {
  return state.error ? (
    <ErrorBox error={state.error} retry={state.reload} />
  ) : (
    <p role="status">
      <LoaderCircle className="spin" size={18} /> Загружаем…
    </p>
  )
}
export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="empty">
      <CalendarDays />
      {children}
    </div>
  )
}
export function Pill({ status }: { status: string }) {
  const labels: Record<string, string> = {
    requested: 'Ожидает подтверждения',
    confirmed: 'Подтверждена',
    assigned: 'Назначено',
    in_progress: 'В работе',
    completed: 'Завершено',
    cancelled: 'Отменено',
  }
  return <span className={'pill ' + status}>{labels[status]}</span>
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
