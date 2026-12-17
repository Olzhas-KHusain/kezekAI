import { useState, type FormEvent } from 'react'
import { Plus, Users, UserPlus, Pencil } from 'lucide-react'
import { api, issue, type Service, type S, type Hours } from '../../api'
import { Empty, ErrorBox, PasswordInput } from '../../components/Common'
import { Schedule } from '../onboarding/Setup'
import { useI18n } from '../../i18n'

type Props = { services: Service[]; hours: S['Hours']; team: S['TeamMember'][]; refresh: () => void }
function initials(name: string) {
  return (
    name
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((word) => word[0]?.toUpperCase() || '')
      .join('') || '?'
  )
}
function Editor({
  member,
  services,
  hours,
  close,
}: Props & { member?: S['TeamMember']; close: (saved: boolean) => void }) {
  const { t } = useI18n()
  const [shifts, set] = useState<Hours[]>(
    member ? hours.employee_hours.filter((x) => x.employee_user_id === member.id) : hours.business_hours,
  )
  const [error, fail] = useState(''),
    [busy, pending] = useState(false),
    [created, track] = useState<string>()
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    pending(true)
    fail('')
    const data = new FormData(e.currentTarget),
      service_ids = data.getAll('service')
    try {
      let id = member?.id || created
      if (id) await api('/admin/team/' + id + '/services', 'PUT', { service_ids })
      else {
        const result = await api<S['TeamMember']>('/admin/team', 'POST', {
          name: data.get('name'),
          email: data.get('email'),
          temporary_password: data.get('password'),
          service_ids,
        })
        id = result.id
        track(id)
      }
      await api('/admin/hours', 'PUT', {
        business_hours: hours.business_hours,
        employee_hours: [
          ...hours.employee_hours.filter((x) => x.employee_user_id !== id),
          ...shifts.map((h) => ({ ...h, employee_user_id: id })),
        ],
      })
      close(true)
    } catch (e) {
      fail(issue(e))
      pending(false)
    }
  }
  return (
    <form onSubmit={save} className="stack admin-editor">
      <div className="section-title-row">
        <span className="section-icon" aria-hidden="true">
          <UserPlus size={19} />
        </span>
        <h2>{member?.name || t('team.newTitle')}</h2>
      </div>
      <section className="card form-section stack">
        {!member && !created && (
          <div className="fields fields-3 team-fields">
            <label>
              {t('team.name')}
              <input name="name" maxLength={160} autoComplete="name" required />
            </label>
            <label>
              {t('team.email')}
              <input name="email" type="email" autoComplete="off" required />
            </label>
            <label>
              {t('team.tempPassword')}
              <PasswordInput
                name="password"
                autoComplete="new-password"
                minLength={8}
                maxLength={256}
                required
                placeholder={t('auth.passwordNew')}
              />
            </label>
          </div>
        )}
        <fieldset className="check-fieldset">
          <legend>{t('team.servicesLegend')}</legend>
          <div className="check-grid">
            {services.map((s) => (
              <label key={s.id} className="tick check-chip">
                <input
                  type="checkbox"
                  name="service"
                  value={s.id}
                  defaultChecked={member?.service_ids.includes(s.id) ?? true}
                />
                {s.name}
              </label>
            ))}
          </div>
        </fieldset>
        <div className="stack">
          <h3>{t('team.schedule')}</h3>
          <Schedule value={shifts} change={set} />
        </div>
        <ErrorBox error={error} />
        {created && <p className="notice">{t('team.created')}</p>}
        <div className="row form-actions">
          <button disabled={busy}>{t('team.save')}</button>
          <button className="link" type="button" onClick={() => close(true)}>
            {t('common.cancel')}
          </button>
        </div>
      </section>
    </form>
  )
}
export function Team(props: Props) {
  const { t } = useI18n()
  const [edit, set] = useState<S['TeamMember'] | 'new'>()
  if (edit)
    return (
      <Editor
        {...props}
        member={edit === 'new' ? undefined : edit}
        close={(saved) => {
          if (saved) props.refresh()
          set(undefined)
        }}
      />
    )
  return (
    <section className="stack admin-section">
      <div className="section-toolbar">
        <span className="count-badge">{props.team.length}</span>
        <button disabled={!props.services.length} onClick={() => set('new')}>
          <Plus size={17} />
          {t('team.add')}
        </button>
      </div>
      {props.team.length === 0 && (
        <Empty icon={<Users />}>{props.services.length ? t('team.emptyAdd') : t('team.emptyNoServices')}</Empty>
      )}
      {props.team.length > 0 && (
        <div className="team-grid">
          {props.team.map((m) => {
            const assigned = props.services.filter((s) => m.service_ids.includes(s.id))
            return (
              <article className="card team-card" key={m.id}>
                <div className="team-card-head">
                  <span className="avatar" aria-hidden="true">
                    {initials(m.name)}
                  </span>
                  <div>
                    <h3>{m.name}</h3>
                    <p>{m.email}</p>
                  </div>
                </div>
                <div className="chip-row">
                  {assigned.length > 0 ? (
                    assigned.map((s) => (
                      <span className="chip" key={s.id}>
                        {s.name}
                      </span>
                    ))
                  ) : (
                    <span className="chip muted">{t('team.noServices')}</span>
                  )}
                </div>
                <div className="card-actions">
                  <button className="soft" onClick={() => set(m)}>
                    <Pencil size={15} />
                    {t('team.servicesAndSchedule')}
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}
