import { useState, type FormEvent } from 'react'
import { Plus, Users } from 'lucide-react'
import { api, issue, type Service, type S, type Hours } from '../../api'
import { Empty, ErrorBox, PasswordInput } from '../../components/Common'
import { Schedule } from '../onboarding/Setup'
import { useI18n } from '../../i18n'

type Props = { services: Service[]; hours: S['Hours']; team: S['TeamMember'][]; refresh: () => void }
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
    <form onSubmit={save} className="card stack">
      <h3>{member?.name || t('team.newTitle')}</h3>
      {!member && !created && (
        <>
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
        </>
      )}
      <fieldset>
        <legend>{t('team.servicesLegend')}</legend>
        {services.map((s) => (
          <label key={s.id} className="tick">
            <input
              type="checkbox"
              name="service"
              value={s.id}
              defaultChecked={member?.service_ids.includes(s.id) ?? true}
            />
            {s.name}
          </label>
        ))}
      </fieldset>
      <h3>{t('team.schedule')}</h3>
      <Schedule value={shifts} change={set} />
      <ErrorBox error={error} />
      {created && <p>{t('team.created')}</p>}
      <div className="row">
        <button disabled={busy}>{t('team.save')}</button>
        <button className="link" type="button" onClick={() => close(true)}>
          {t('common.cancel')}
        </button>
      </div>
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
    <div className="stack">
      <div>
        <button disabled={!props.services.length} onClick={() => set('new')}>
          <Plus size={17} />
          {t('team.add')}
        </button>
      </div>
      {props.team.length === 0 && (
        <Empty icon={<Users />}>{props.services.length ? t('team.emptyAdd') : t('team.emptyNoServices')}</Empty>
      )}
      {props.team.map((m) => (
        <article className="card spread" key={m.id}>
          <div>
            <h3>{m.name}</h3>
            <p>{m.email}</p>
            <p>
              {props.services
                .filter((s) => m.service_ids.includes(s.id))
                .map((s) => s.name)
                .join(' · ') || t('team.noServices')}
            </p>
          </div>
          <button className="soft" onClick={() => set(m)}>
            {t('team.servicesAndSchedule')}
          </button>
        </article>
      ))}
    </div>
  )
}
