import { useEffect, useState } from 'react'
import { CalendarDays } from 'lucide-react'
import { api, formatBusinessDate, formatBusinessTime, type Booking } from '../../api'
import { StatusPill, Empty } from '../../components/Common'

export function CustomerPage({ setError }: { setError: (value: string) => void }) {
  const [bookings, setBookings] = useState<Booking[]>([])
  const refresh = () => api<Booking[]>('/bookings/mine').then(setBookings).catch((e) => setError(e.message))
  useEffect(() => { refresh() }, [])
  async function cancel(booking: Booking) {
    try { await api(`/bookings/${booking.id}/cancel`, { method: 'POST' }); refresh() } catch (e) { setError((e as Error).message) }
  }
  return <><div className="page-heading"><div><div className="eyebrow"><span className="live-dot" /> ВАШИ ЗАПИСИ</div><h1>Мои записи</h1><p>Здесь собраны все ваши бронирования.</p></div></div><section className="panel table-panel">{bookings.length ? bookings.map((booking) => <div className="booking-list-row customer-booking-row" key={booking.id}><div className="booking-time"><strong>{formatBusinessTime(booking.start_at)}</strong><span>{formatBusinessDate(booking.start_at, { day: 'numeric', month: 'short' })}</span></div><div className="booking-service"><strong>Запись {booking.id.slice(0, 8)}</strong><span>Услуга · {booking.service_id.slice(0, 6)}</span></div><StatusPill status={booking.status} />{['requested', 'confirmed'].includes(booking.status) && <button className="button button-outline button-small" onClick={() => cancel(booking)}>Отменить</button>}</div>) : <Empty icon={<CalendarDays size={20} />} title="Записей пока нет" body="Откройте публичную ссылку бизнеса, чтобы выбрать время." />}</section></>
}
