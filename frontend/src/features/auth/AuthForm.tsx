import { useState, type FormEvent } from 'react'
import { ArrowRight } from 'lucide-react'
import { api, issue, type Session, type User } from '../../api'
import { Brand, ErrorBox } from '../../components/Common'

export function Credentials({ register }: { register: boolean }) {
  return (
    <>
      {register && (
        <label>
          Имя
          <input required name="name" autoComplete="name" maxLength={160} placeholder="Имя и фамилия" />
        </label>
      )}
      <label>
        Электронная почта
        <input type="email" name="email" required autoComplete="email" placeholder="name@example.com" />
      </label>
      <label>
        Пароль
        <input
          type="password"
          name="password"
          required
          minLength={register ? 12 : 1}
          maxLength={256}
          placeholder={register ? 'Не менее 12 символов' : 'Введите пароль'}
          autoComplete={register ? 'new-password' : 'current-password'}
        />
      </label>
    </>
  )
}

export function AuthForm({ done, compact = false }: { done: (u: User) => void; compact?: boolean }) {
  const [register, setRegister] = useState(false),
    [pending, setPending] = useState(false),
    [error, setError] = useState('')
  async function send(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (pending) return
    setPending(true)
    setError('')
    try {
      done(
        (
          await api<Session>(
            register ? '/auth/register' : '/auth/token',
            'POST',
            Object.fromEntries(new FormData(e.currentTarget)),
          )
        ).user,
      )
    } catch (e) {
      setError(issue(e))
    } finally {
      setPending(false)
    }
  }
  return (
    <form className="stack" onSubmit={send}>
      <h2>{register ? 'Регистрация клиента' : compact ? 'Войти для записи' : 'С возвращением'}</h2>
      {!compact && <p>Войдите в свой кабинет KezekAI</p>}
      <Credentials register={register} />
      <ErrorBox error={error} />
      <button disabled={pending}>
        {pending ? 'Подождите…' : register ? 'Создать аккаунт' : 'Войти'}
        <ArrowRight size={17} />
      </button>
      <button
        type="button"
        className="link"
        onClick={() => {
          setRegister(!register)
          setError('')
        }}
      >
        {register ? 'Уже есть аккаунт? Войти' : 'Зарегистрироваться как клиент'}
      </button>
    </form>
  )
}
export function AuthScreen({ done }: { done: (u: User) => void }) {
  return (
    <main className="welcome">
      <section>
        <Brand />
        <div className="welcome-copy">
          <h1>
            Всё в своё
            <br />
            время.
          </h1>
          <p>Онлайн-запись и расписание команды в одном месте.</p>
        </div>
        <div className="illustration" aria-hidden>
          <div className="sheet">
            <i />
            <i />
            <i />
            <i />
            <i />
            <i />
            <i />
            <i />
          </div>
          <div className="dial">
            <i />
            <b />
          </div>
        </div>
      </section>
      <div className="auth-pane">
        <div>
          <AuthForm done={done} />
          <hr />
          <p>Принимаете клиентов?</p>
          <a className="button soft" href="/setup">
            Создать бизнес <ArrowRight size={16} />
          </a>
        </div>
      </div>
    </main>
  )
}
