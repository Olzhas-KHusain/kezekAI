import {
  ArrowRight,
  Clock,
  Globe,
  Instagram,
  MapPin,
  MessageCircle,
  Phone,
  Send,
  Scissors,
} from 'lucide-react'
import { apiBase, money, useData, type S } from '../../api'
import { Empty, Wait, Breadcrumb } from '../../components/Common'
import { useI18n, type Key } from '../../i18n'

const days: Key[] = [
  'weekday.0',
  'weekday.1',
  'weekday.2',
  'weekday.3',
  'weekday.4',
  'weekday.5',
  'weekday.6',
]

function host(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return url
  }
}

export function CompanyProfile({ slug }: { slug: string }) {
  const { t } = useI18n()
  const state = useData<S['PublicBusiness']>(
    '/public/businesses/' + encodeURIComponent(slug),
  )
  const b = state.data
  if (!b) return <Wait state={state} />
  const travel = b.mode === 'at_customer'
  const photo = b.photo_url ? apiBase + b.photo_url : ''
  const contacts = [
    b.phone && {
      href: 'tel:' + b.phone.replace(/[^0-9+]/g, ''),
      label: b.phone,
      icon: Phone,
    },
    b.instagram && { href: b.instagram, label: host(b.instagram), icon: Instagram },
    b.telegram && { href: b.telegram, label: host(b.telegram), icon: Send },
    b.whatsapp && { href: b.whatsapp, label: host(b.whatsapp), icon: MessageCircle },
    b.website && { href: b.website, label: host(b.website), icon: Globe },
  ].filter(Boolean) as { href: string; label: string; icon: typeof Phone }[]
  return (
    <div className="stack company">
      <Breadcrumb items={[{ label: t('nav.catalog'), href: '/' }, { label: b.name }]} />
      <section className="card company-hero">
        <div className="company-photo">
          {photo ? (
            <img src={photo} alt={t('company.photo') + ' — ' + b.name} />
          ) : (
            <span aria-hidden>{(b.name[0] || '').toUpperCase()}</span>
          )}
        </div>
        <div className="stack company-head">
          <h1>{b.name}</h1>
          <div className="row company-meta">
            <MapPin size={17} />
            {travel ? (
              t('booking.travel')
            ) : b.address ? (
              <a
                target="_blank"
                rel="noreferrer"
                href={
                  'https://www.google.com/maps/search/?api=1&query=' +
                  encodeURIComponent(b.address)
                }
              >
                {b.address}
              </a>
            ) : null}
            <span>{t('booking.almatyTime')}</span>
          </div>
          {b.description && <p className="company-about">{b.description}</p>}
          <div className="row">
            <a className="button" href={'/book/' + b.slug}>
              {t('company.book')} <ArrowRight size={16} />
            </a>
            {b.owner_user_id && (
              <a className="button soft" href={'/chat?user=' + b.owner_user_id}>
                {t('admin.openChat')}
              </a>
            )}
          </div>
        </div>
      </section>
      <div className="checkout">
        <section className="stack">
          <h2>{t('company.services')}</h2>
          {b.services.length ? (
            <div className="stack">
              {b.services.map((s) => (
                <article className="card company-service" key={s.id}>
                  <div className="stack company-service-info">
                    <h3>{s.name}</h3>
                    {s.description && <p>{s.description}</p>}
                    <small>
                      <Clock size={14} /> {t('common.min', { n: s.duration_minutes })}
                    </small>
                  </div>
                  <div className="company-service-buy">
                    <strong>{money(s.price_kzt)}</strong>
                    <a className="button soft" href={'/book/' + b.slug + '?service=' + s.id}>
                      {t('company.book')}
                    </a>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <Empty icon={<Scissors />}>{t('booking.noServices')}</Empty>
          )}
        </section>
        <aside className="stack">
          <section className="card stack">
            <h3>{t('company.contacts')}</h3>
            {contacts.length ? (
              contacts.map((c) => (
                <a
                  className="contact-link"
                  key={c.href}
                  href={c.href}
                  target="_blank"
                  rel="noreferrer"
                >
                  <c.icon size={16} />
                  {c.label}
                </a>
              ))
            ) : (
              <p>{t('company.noContacts')}</p>
            )}
          </section>
          {b.hours.length > 0 && (
            <section className="card stack">
              <h3>{t('company.hours')}</h3>
              <div className="hours-list">
                {days.map((key, weekday) => {
                  const row = b.hours.find((h) => h.weekday === weekday)
                  return (
                    <div key={key}>
                      <span>{t(key)}</span>
                      <span>
                        {row
                          ? row.opens_at.slice(0, 5) + '–' + row.closes_at.slice(0, 5)
                          : t('schedule.dayOff')}
                      </span>
                    </div>
                  )
                })}
              </div>
            </section>
          )}
        </aside>
      </div>
    </div>
  )
}
