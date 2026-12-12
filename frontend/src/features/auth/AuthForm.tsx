import { useState, type FormEvent } from 'react'
import { ArrowRight, ShieldCheck, X } from 'lucide-react'
import { api, type Session } from '../../api'
import { Brand } from '../../components/Common'

type AuthMode = 'login' | 'register'
export function AuthScreen({ onAuth }: { onAuth: (session: Session) => void }) {
  const [mode, setMode] = useState<AuthMode>('login')
  const [error, setError] = useState('')
  return <div className="auth-page"><div className="auth-left"><Brand light /><div className="auth-promo"><span className="eyebrow">РАБОТАТЬ ПРОЩЕ</span><h1>Порядок в расписании.<br /><em>Свободная голова.</em></h1><p>Записи, расписание команды и онлайн-бронирование — в одном рабочем пространстве.</p><div className="auth-preview"><div className="preview-dot" /><span>Расписание обновлено</span><strong>только что</strong></div></div><div className="auth-left-footer">KezekAI <span>© 2026</span></div></div><div className="auth-right"><div className="auth-card"><span className="eyebrow">ВАШЕ ПРОСТРАНСТВО</span><h2>{mode === 'login' ? 'С возвращением' : 'Создайте аккаунт'}</h2><p>{mode === 'login' ? 'Войдите, чтобы продолжить работу.' : 'Регистрация создаёт аккаунт клиента. Сотрудников добавляет администратор.'}</p><AuthForm mode={mode} onAuth={onAuth} onError={setError} />{error && <div className="inline-error"><span>{error}</span></div>}<div className="auth-switch">{mode === 'login' ? 'Ещё нет аккаунта?' : 'Уже есть аккаунт?'} <button onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>{mode === 'login' ? 'Создать аккаунт' : 'Войти'}</button></div><div className="auth-divider"><span>ВХОД ЗАЩИЩЁН СЕССИЕЙ</span></div><div className="auth-security"><ShieldCheck size={15} /> Доступ к данным проверяется на сервере</div></div></div></div>
}

export function AuthModal({ mode, onMode, onClose, onAuth }: { mode: AuthMode; onMode: (mode: AuthMode) => void; onClose: () => void; onAuth: (session: Session) => void }) {
  const [error, setError] = useState('')
  return <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><div className="modal-card auth-modal"><button className="modal-close icon-button" onClick={onClose} aria-label="Закрыть"><X size={18} /></button><span className="eyebrow">{mode === 'login' ? 'ВОЙТИ И ПРОДОЛЖИТЬ' : 'СОЗДАТЬ АККАУНТ'}</span><h2>{mode === 'login' ? 'Ваш аккаунт' : 'Регистрация'}</h2><p>Для записи нужен аккаунт — так вы сможете посмотреть или отменить бронирование.</p><AuthForm mode={mode} onAuth={onAuth} onError={setError} />{error && <div className="inline-error"><span>{error}</span></div>}<div className="auth-switch">{mode === 'login' ? 'Нет аккаунта?' : 'Уже зарегистрированы?'} <button onClick={() => { onMode(mode === 'login' ? 'register' : 'login'); setError('') }}>{mode === 'login' ? 'Создать' : 'Войти'}</button></div></div></div>
}

export function AuthForm({ mode, onAuth, onError }: { mode: AuthMode; onAuth: (session: Session) => void; onError: (error: string) => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [loading, setLoading] = useState(false)
  async function submit(event: FormEvent) {
    event.preventDefault(); setLoading(true); onError('')
    try { onAuth(await api<Session>(mode === 'login' ? '/auth/token' : '/auth/register', { method: 'POST', body: JSON.stringify({ email, password, ...(mode === 'register' ? { name } : {}) }) })) }
    catch (e) { onError((e as Error).message) } finally { setLoading(false) }
  }
  return <form className="auth-form" onSubmit={submit}>{mode === 'register' && <label>Как к вам обращаться<input required autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Имя и фамилия" /></label>}<label>Электронная почта<input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@example.com" /></label><label>Пароль<input type="password" required minLength={mode === 'register' ? 12 : 1} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={password} onChange={(e) => setPassword(e.target.value)} placeholder={mode === 'register' ? 'Не менее 12 символов' : 'Введите пароль'} /></label><button className="button button-dark button-full" disabled={loading}>{loading ? 'Загружаем…' : mode === 'login' ? 'Войти' : 'Создать аккаунт'} <ArrowRight size={16} /></button></form>
}
