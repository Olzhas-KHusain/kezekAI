import { type ReactNode } from 'react'
import { ArrowUpRight } from 'lucide-react'
import { formatBusinessDate, formatBusinessTime, type Booking, type Service, type User } from '../api'

export function Brand({ light = false }: { light?: boolean }) {
  return <div className={`brand ${light ? 'brand-light' : ''}`}><span className="brand-mark"><span /><span /><span /></span><span>kezek<span className="brand-ai">AI</span></span></div>
}

export function mapsUrl(address?: string | null) {
  return address ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(address)}` : null
}

export function Metric({ icon, label, value, note, color }: { icon: ReactNode; label: string; value: string; note: string; color: string }) {
  return <div className="metric-card"><span className={`metric-icon ${color}`}>{icon}</span><span className="metric-label">{label}</span><strong className="metric-value">{value}<small>{note}</small></strong><span className="metric-trend"><ArrowUpRight size={13} /> За день</span></div>
}

export function BookingRow({ booking, services }: { booking: Booking; services: Service[] }) {
  const service = services.find((item) => item.id === booking.service_id)
  return <div className="booking-row"><div className="booking-avatar">{service?.name.slice(0, 1) || 'З'}</div><div className="booking-info"><strong>{service?.name || `Запись ${booking.id.slice(0, 6)}`}</strong><span>Клиент · {booking.id.slice(0, 8)}</span></div><div className="booking-time"><strong>{formatBusinessTime(booking.start_at)}</strong><span>{formatBusinessDate(booking.start_at, { day: 'numeric', month: 'short' })}</span></div><StatusPill status={booking.status} /></div>
}

export function StatusPill({ status }: { status: string }) {
  const labels: Record<string, string> = { requested: 'Новая', confirmed: 'Подтверждена', cancelled: 'Отменена', completed: 'Завершена', assigned: 'Назначено', in_progress: 'В работе' }
  return <span className={`status-pill status-${status}`}><i />{labels[status] || status}</span>
}

export function Empty({ icon, title, body }: { icon: ReactNode; title: string; body: string }) {
  return <div className="empty-state"><span className="empty-icon">{icon}</span><strong>{title}</strong><p>{body}</p></div>
}

export function roleName(role: User['role']) {
  return role === 'admin' ? 'Администратор' : role === 'employee' ? 'Сотрудник' : 'Клиент'
}

export function pageSubtitle(section: string) {
  const subtitles: Record<string, string> = { 'Календарь': 'Просматривайте бронирования в часовом поясе бизнеса.', 'Записи': 'Управляйте заявками и подтверждайте выбранное время.', 'График': 'Часы бизнеса и сотрудников определяют доступность записи.', 'Услуги': 'Каталог услуг и длительность для точного расчёта слотов.', 'Команда': 'Роли и область доступа участников бизнеса.', 'Интеграции': 'Внешние сервисы и состояние подключений.' }
  return subtitles[section] || ''
}
