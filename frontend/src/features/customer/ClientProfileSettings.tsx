import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react'
import { ChevronDown, UserRound } from 'lucide-react'
import { api, apiBase, issue, useData, type S } from '../../api'
import { ErrorBox } from '../../components/Common'
import { useI18n, type Key } from '../../i18n'

type Directory = { cities: { id: number; name: string }[] }

export function ClientProfileSettings() {
  const { t } = useI18n()
  const state = useData<S['ClientProfile']>('/profile/me')
  const directory = useData<Directory>('/public/directory')
  const [photo, setPhoto] = useState<string | null>(null)
  const [photoBusy, setPhotoBusy] = useState(false)
  const [photoError, setPhotoError] = useState('')
  const [photoMessage, setPhotoMessage] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const file = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (state.data) setPhoto(state.data.photo_url)
  }, [state.data])

  async function uploadPhoto(e: ChangeEvent<HTMLInputElement>) {
    const chosen = e.target.files?.[0]
    e.target.value = ''
    if (!chosen) return
    setPhotoError('')
    setPhotoMessage('')
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(chosen.type)) {
      setPhotoError(t('profile.photoType'))
      return
    }
    if (chosen.size > 2 * 1024 * 1024) {
      setPhotoError(t('profile.photoTooBig'))
      return
    }
    setPhotoBusy(true)
    try {
      const data = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader()
        reader.onload = () => resolve(String(reader.result).split(',')[1] || '')
        reader.onerror = () => reject(new Error('read'))
        reader.readAsDataURL(chosen)
      })
      const updated = await api<S['ClientProfile']>('/profile/me/photo', 'POST', {
        content_type: chosen.type,
        data,
      })
      setPhoto(updated.photo_url)
      setPhotoMessage(t('profile.photoSaved'))
      state.reload()
    } catch (err) {
      setPhotoError(issue(err))
    } finally {
      setPhotoBusy(false)
    }
  }

  async function removePhoto() {
    setPhotoError('')
    setPhotoMessage('')
    setPhotoBusy(true)
    try {
      const updated = await api<S['ClientProfile']>('/profile/me/photo', 'DELETE')
      setPhoto(updated.photo_url)
      setPhotoMessage(t('profile.photoRemoved'))
      state.reload()
    } catch (err) {
      setPhotoError(issue(err))
    } finally {
      setPhotoBusy(false)
    }
  }

  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await api<S['ClientProfile']>('/profile/me', 'PUT', {
        name: form.get('name'),
        description: form.get('description'),
        city_id: form.get('city_id') ? Number(form.get('city_id')) : null,
        phone: form.get('phone'),
        instagram: form.get('instagram'),
        telegram: form.get('telegram'),
        whatsapp: form.get('whatsapp'),
        website: form.get('website'),
        profile_visible: form.get('profile_visible') === 'on',
      })
      state.reload()
      setMessage(t('clientProfile.saved'))
    } catch (err) {
      setError(issue(err))
    } finally {
      setBusy(false)
    }
  }

  if (!state.data) return null
  const p = state.data
  return (
    <details className="card settings-card profile-settings">
      <summary className="settings-summary">
        <span className="section-icon" aria-hidden="true">
          <UserRound size={19} />
        </span>
        <span className="settings-summary-text">
          <strong>{t('profile.clientTitle')}</strong>
          <small>{p.name}</small>
        </span>
        <ChevronDown className="settings-chevron" size={18} aria-hidden="true" />
      </summary>
      <div className="settings-body stack">
        <div className="photo-editor">
          <div className="photo-preview">
            {photo ? (
              <img src={apiBase + photo} alt={t('profile.photo')} width={96} height={96} />
            ) : (
              <div className="photo-empty" aria-hidden>
                {(p.name[0] || '').toUpperCase()}
              </div>
            )}
            <div className="stack photo-actions">
              <strong>{t('profile.photo')}</strong>
              <div className="row">
                <button
                  type="button"
                  className="soft"
                  disabled={photoBusy}
                  onClick={() => file.current?.click()}
                >
                  {photoBusy ? t('common.loading') : t('profile.photoChoose')}
                </button>
                {photo && (
                  <button
                    type="button"
                    className="link danger"
                    disabled={photoBusy}
                    onClick={removePhoto}
                  >
                    {t('profile.photoRemove')}
                  </button>
                )}
              </div>
              <small>{t('profile.photoHint')}</small>
            </div>
            <input
              ref={file}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              hidden
              onChange={uploadPhoto}
              aria-label={t('profile.photoChoose')}
            />
          </div>
          <ErrorBox error={photoError} />
          <span role="status">{photoMessage}</span>
        </div>
        <hr />
        <form className="stack" onSubmit={save}>
          <div className="fields fields-2">
            <label>
              {t('auth.name')}
              <input name="name" required maxLength={160} autoComplete="name" defaultValue={p.name} />
            </label>
            <label>
              {t('profile.city')}
              <select name="city_id" defaultValue={p.city_id ? String(p.city_id) : ''}>
                <option value="">{t('profile.cityNotSet')}</option>
                {directory.data?.cities.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label>
            {t('profile.clientDescription')}
            <textarea
              name="description"
              rows={4}
              maxLength={2000}
              defaultValue={p.description || ''}
              placeholder={t('profile.clientDescriptionPlaceholder')}
            />
          </label>
          <label>
            {t('profile.phone')}
            <input
              name="phone"
              type="tel"
              autoComplete="tel"
              inputMode="tel"
              maxLength={40}
              defaultValue={p.phone || ''}
              placeholder={t('profile.phonePlaceholder')}
            />
          </label>
          <div className="fields profile-links">
            {(['instagram', 'telegram', 'whatsapp', 'website'] as const).map((name) => (
              <label key={name}>
                {t(('profile.' + name) as Key)}
                <input
                  name={name}
                  type="url"
                  inputMode="url"
                  autoComplete="url"
                  maxLength={300}
                  defaultValue={p[name] || ''}
                  placeholder={t('profile.linkPlaceholder')}
                />
              </label>
            ))}
          </div>
          <label className="check-card">
            <input type="checkbox" name="profile_visible" defaultChecked={p.profile_visible} />
            <span>{t('profile.visibility')}</span>
          </label>
          <ErrorBox error={error} />
          <div className="row form-actions">
            <button disabled={busy}>
              {busy ? t('auth.waiting') : t('profile.save')}
            </button>
            <a className="link" target="_blank" rel="noreferrer" href={'/client/' + p.id}>
              {t('profile.openPublic')}
            </a>
            <span role="status">{message}</span>
          </div>
        </form>
      </div>
    </details>
  )
}
