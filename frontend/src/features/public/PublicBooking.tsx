import { useEffect, useState, type FormEvent } from 'react'
import { ArrowRight, ArrowUpRight, CalendarDays, Check, MapPin, ShieldCheck, Sparkles, WandSparkles, X } from 'lucide-react'
import { api, formatBusinessDate, formatBusinessTime, getSavedUser, localBusinessDate, saveSession, type Booking, type Business, type Recommendation, type Session, type Slot, type User } from '../../api'
import { AuthModal } from '../../features/auth/AuthForm'
import { Brand, mapsUrl } from '../../components/Common'

type AuthMode = 'login' | 'register'
export function PublicBooking({ slug }: { slug: string }) {
  const [business, setBusiness] = useState<Business | null>(null)
  const [serviceId, setServiceId] = useState('')
  const [day, setDay] = useState(localBusinessDate())
  const [slots, setSlots] = useState<Slot[]>([])
  const [selected, setSelected] = useState<Slot | null>(null)
  const [description, setDescription] = useState('')
  const [recommendations, setRecommendations] = useState<Recommendation | null>(null)
  const [user, setUser] = useState<User | null>(getSavedUser())
  const [authMode, setAuthMode] = useState<AuthMode | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const service = business?.services.find((item) => item.id === serviceId)

  useEffect(() => { api<Business>(`/public/businesses/${encodeURIComponent(slug)}`).then((value) => { setBusiness(value); setServiceId(value.services[0]?.id || '') }).catch((e) => setError(e.message)) }, [slug])
  useEffect(() => {
    if (!serviceId) return
    setSelected(null)
    api<{ slots: Slot[] }>(`/public/businesses/${encodeURIComponent(slug)}/availability?service_id=${serviceId}&day=${day}`).then((data) => setSlots(data.slots)).catch((e) => { setSlots([]); setError(e.message) })
  }, [slug, serviceId, day])

  async function getRecommendation(event: FormEvent) {
    event.preventDefault(); setLoading(true); setError('')
    try { setRecommendations(await api<Recommendation>(`/public/businesses/${encodeURIComponent(slug)}/recommendations`, { method: 'POST', body: JSON.stringify({ request_text: description }) })) }
    catch (e) { setError((e as Error).message) } finally { setLoading(false) }
  }
  async function submitBooking() {
    if (!selected || !service) return
    if (!user) { setAuthMode('login'); return }
    setLoading(true); setError('')
    try {
      await api<Booking>('/bookings', { method: 'POST', headers: { 'Idempotency-Key': crypto.randomUUID() }, body: JSON.stringify({ business_slug: slug, service_id: service.id, employee_user_id: selected.employee_user_id, starts_at: selected.starts_at, request_text: description || null }) })
      setSuccess(true)
    } catch (e) { setError((e as Error).message) } finally { setLoading(false) }
  }
  function authDone(session: Session) { setUser(saveSession(session)); setAuthMode(null) }

  if (!business) return <div className="booking-loading"><Brand /><div className="loading-line" />{error && <p>{error}</p>}</div>
  return <div className="booking-page"><header className="booking-header"><a href="/"><Brand /></a><div className="booking-secure"><ShieldCheck size={15} /> Безопасная запись</div></header><main className="booking-layout"><section className="booking-intro"><span className="public-overline"><span className="public-line" /> ЗАПИСЬ ОНЛАЙН</span><h1>Выберите время,<br /><em>мы вас ждём.</em></h1><p className="booking-intro-copy">Запишитесь онлайн в удобное время. Вся информация о записи останется в вашем аккаунте.</p><div className="business-public-card"><div className="public-business-mark">{business.name.slice(0, 1)}</div><div><strong>{business.name}</strong><span><MapPin size={13} /> {business.address || 'Алматы'} · {business.timezone}</span>{mapsUrl(business.address) && <a className="map-link" href={mapsUrl(business.address)!} target="_blank" rel="noreferrer">Маршрут <ArrowUpRight size={12} /></a>}</div><ArrowUpRight size={15} /></div><div className="public-trust"><span><Check size={13} /> Заявка сохранится в аккаунте</span><span><Check size={13} /> Управление записью онлайн</span></div></section><section className="booking-form-panel">
      {success ? <div className="success-state"><div className="success-mark"><Check size={26} /></div><span className="eyebrow">ЗАЯВКА ОТПРАВЛЕНА</span><h2>Вы записаны.</h2><p>Заявка сохранена. После подтверждения бизнеса запись появится в вашем аккаунте.</p><a href="/" className="button button-dark">Перейти в аккаунт <ArrowRight size={16} /></a></div> : <>
        <div className="form-panel-head"><span className="step-count">ШАГ 01 <span>/ 03</span></span><h2>Что вас интересует?</h2><p>Выберите услугу или опишите, что вам нужно.</p></div>
        <form className="recommend-form" onSubmit={getRecommendation}><label htmlFor="request-text">Опишите свой запрос</label><div className="request-entry"><textarea id="request-text" value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Например: хочу обсудить проект или получить консультацию…" rows={3} /><button className="recommend-button" type="submit" disabled={description.trim().length < 2 || loading} aria-label="Подобрать услугу"><Sparkles size={16} /> <span>{loading ? 'Ищем…' : 'Подобрать'}</span></button></div></form>
        {recommendations?.source === 'deterministic_fallback' && <div className="fallback-note"><Sparkles size={13} /> Сейчас работает автоматический подбор по каталогу и расписанию.</div>}
        {recommendations?.candidates?.length ? <div className="recommendation-result"><span className="eyebrow">МОЖЕТ ПОДОЙТИ</span>{recommendations.candidates.map((candidate) => <button className={`recommendation-card ${serviceId === candidate.service_id ? 'selected' : ''}`} key={candidate.service_id} onClick={() => { setServiceId(candidate.service_id); setDay(localBusinessDate(new Date(candidate.starts_at))) }}><span className="recommendation-icon"><WandSparkles size={15} /></span><span><strong>{candidate.service_name}</strong><small>{formatBusinessDate(candidate.starts_at, { weekday: 'short', day: 'numeric', month: 'short' })} · {formatBusinessTime(candidate.starts_at)}</small></span><ArrowRight size={15} /></button>)}</div> : null}
        <div className="form-divider"><span>ИЛИ ВЫБЕРИТЕ УСЛУГУ</span></div><div className="service-picker">{business.services.map((item) => <button key={item.id} className={`public-service ${serviceId === item.id ? 'chosen' : ''}`} onClick={() => setServiceId(item.id)}><span className="service-radio">{serviceId === item.id && <i />}</span><span className="public-service-copy"><strong>{item.name}</strong><small>{item.duration_minutes} минут · буфер {item.buffer_minutes} мин</small></span><span className="service-price">—</span></button>)}</div>
        <div className="date-picker-row"><div><span className="eyebrow">ДАТА И ВРЕМЯ</span><strong>Выберите слот</strong></div><label className="date-input-wrap"><CalendarDays size={15} /><input type="date" min={localBusinessDate()} value={day} onChange={(e) => setDay(e.target.value)} /></label></div><div className="slots-grid">{slots.length ? slots.map((slot) => <button key={`${slot.employee_user_id}:${slot.starts_at}`} className={`slot-button ${selected?.starts_at === slot.starts_at && selected.employee_user_id === slot.employee_user_id ? 'selected-slot' : ''}`} onClick={() => setSelected(slot)}>{formatBusinessTime(slot.starts_at)}</button>) : <div className="no-slots">На эту дату нет свободного времени. Попробуйте другой день.</div>}</div>
        <div className="booking-submit-row"><span className="submit-note"><ShieldCheck size={15} /> Сначала нужна авторизация</span><button className="button button-primary" disabled={!selected || loading} onClick={submitBooking}>{loading ? 'Отправляем…' : 'Продолжить'} <ArrowRight size={16} /></button></div>
      </>}
      {error && <div className="inline-error"><span>{error}</span><button onClick={() => setError('')} aria-label="Закрыть"><X size={14} /></button></div>}
    </section></main><footer className="booking-footer"><span><Brand /></span><span>Управление расписанием от KezekAI</span><span>Алматы · UTC+5</span></footer>{authMode && <AuthModal mode={authMode} onMode={setAuthMode} onClose={() => setAuthMode(null)} onAuth={authDone} />}</div>
}
