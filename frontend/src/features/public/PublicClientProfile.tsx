import { Globe, Instagram, MapPin, MessageCircle, Phone, Send } from 'lucide-react'
import { apiBase, useData, type S } from '../../api'
import { ErrorBox, Wait } from '../../components/Common'
import { useI18n } from '../../i18n'

type Directory = { cities: { id: number; name: string }[] }

function host(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return url
  }
}

export function PublicClientProfile({ id }: { id: string }) {
  const { t } = useI18n()
  const state = useData<S['PublicClientProfile']>(
    '/public/clients/' + encodeURIComponent(id),
  )
  const directory = useData<Directory>('/public/directory')
  if (!state.data) {
    return state.error ? <ErrorBox error={t('clientProfile.notFound')} /> : <Wait state={state} />
  }
  const p = state.data
  const photo = p.photo_url ? apiBase + p.photo_url : ''
  const city = directory.data?.cities.find((c) => c.id === p.city_id)?.name
  const contacts = [
    p.phone && {
      href: 'tel:' + p.phone.replace(/[^0-9+]/g, ''),
      label: p.phone,
      icon: Phone,
    },
    p.instagram && { href: p.instagram, label: host(p.instagram), icon: Instagram },
    p.telegram && { href: p.telegram, label: host(p.telegram), icon: Send },
    p.whatsapp && { href: p.whatsapp, label: host(p.whatsapp), icon: MessageCircle },
    p.website && { href: p.website, label: host(p.website), icon: Globe },
  ].filter(Boolean) as { href: string; label: string; icon: typeof Phone }[]
  return (
    <div className="stack company">
      <section className="card company-hero">
        <div className="company-photo">
          {photo ? (
            <img src={photo} alt={t('profile.photo') + ' — ' + p.name} />
          ) : (
            <span aria-hidden>{(p.name[0] || '').toUpperCase()}</span>
          )}
        </div>
        <div className="stack company-head">
          <h1>{p.name}</h1>
          {city && (
            <div className="row company-meta">
              <MapPin size={17} />
              {city}
            </div>
          )}
          {p.description && <p className="company-about">{p.description}</p>}
          <div className="row">
            <a className="button" href={'/chat?user=' + p.id}>
              {t('admin.openChat')}
            </a>
          </div>
        </div>
      </section>
      <section className="card stack">
        <h2>{t('clientProfile.contacts')}</h2>
        {contacts.length ? (
          <div className="stack">
            {contacts.map((c) => (
              <a
                key={c.href}
                className="row"
                href={c.href}
                target={c.href.startsWith('tel:') ? undefined : '_blank'}
                rel="noreferrer"
              >
                <c.icon size={17} />
                {c.label}
              </a>
            ))}
          </div>
        ) : (
          <p className="hint">{t('clientProfile.noContacts')}</p>
        )}
      </section>
    </div>
  )
}
