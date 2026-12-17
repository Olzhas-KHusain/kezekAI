import { useEffect, useState } from 'react'
import { api, useData, money, issue } from '../../api'
import { Wait, ErrorBox, Empty, ProfileIcon } from '../../components/Common'
import { ChevronDown, Compass, SearchX } from 'lucide-react'
import { useI18n } from '../../i18n'
import { cityMatches, cityName, regionName } from '../../geo'
import { categoryName } from '../../categories'

type City = {
  id: number
  name: string
  aliases: string
  latitude: number | null
  longitude: number | null
  region: string
}
type Directory = { cities: City[]; categories: { id: string; name: string }[] }
type Item = {
  id: string
  name: string
  business_name: string
  slug: string
  city_id: number | null
  category: string | null
  price_kzt: number
  duration_minutes: number
}
export function CitySelect({
  cities,
  value,
  onChange,
}: {
  cities: City[]
  value: string
  onChange: (v: string) => void
}) {
  const { t, lang } = useI18n()
  const [query, setQuery] = useState('')
  const matches = cities.filter((c) => cityMatches(c, query)).slice(0, 100)
  const selected = cities.find((c) => String(c.id) === value)
  return (
    <div className="stack">
      <label>
        {t('catalog.citySearch')}
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={t('catalog.cityPlaceholder')}
        />
      </label>
      <label>
        {t('catalog.city')}
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          <option value="">{t('catalog.allKz')}</option>
          {selected && !matches.includes(selected) && (
            <option value={selected.id}>{cityName(selected, lang)}</option>
          )}
          {matches.map((c) => (
            <option key={c.id} value={c.id}>
              {cityName(c, lang)} · {regionName(c.region, lang)}
            </option>
          ))}
        </select>
      </label>
    </div>
  )
}
export function Catalog() {
  const { t, lang } = useI18n()
  const directory = useData<Directory>('/public/directory')
  const [city, setCity] = useState(
    () => localStorage.getItem('kezek-city-csv-v1') || '',
  )
  const [search, setSearch] = useState(''),
    [q, setQ] = useState(''),
    [category, setCategory] = useState(''),
    [page, setPage] = useState(1)
  const [error, fail] = useState(''),
    [busy, setBusy] = useState(false),
    [suggest, setSuggest] = useState<City>()
  const knownCity =
    !city || !!directory.data?.cities.some((c) => String(c.id) === city)
  const filterCity = knownCity ? city : ''
  const params = new URLSearchParams({ q, page: String(page) })
  if (filterCity) params.set('city_id', filterCity)
  if (category) params.set('category', category)
  // Do not query with a saved city until the directory confirms it exists.
  const waitForDirectory = !!city && !directory.data && !directory.error
  const state = useData<{ items: Item[]; total: number }>(
    waitForDirectory ? null : '/public/catalog?' + params,
  )
  useEffect(() => {
    if (!directory.data || !city) return
    if (!directory.data.cities.some((c) => String(c.id) === city)) {
      setCity('')
      localStorage.setItem('kezek-city-csv-v1', '')
      setPage(1)
      setSuggest(undefined)
    }
  }, [directory.data, city])
  function choose(v: string) {
    setCity(v)
    localStorage.setItem('kezek-city-csv-v1', v)
    setPage(1)
    setSuggest(undefined)
  }
  function locate() {
    fail('')
    if (!navigator.geolocation) {
      fail(t('catalog.geoUnavailable'))
      return
    }
    setBusy(true)
    navigator.geolocation.getCurrentPosition(
      async (p) => {
        try {
          const found = await api<{ configured: boolean; city_id: number | null }>(
            `/public/geocode?lat=${p.coords.latitude}&lon=${p.coords.longitude}`,
          )
          const city = directory.data?.cities.find((c) => c.id === found.city_id)
          if (city) {
            setBusy(false)
            setSuggest(city)
            return
          }
        } catch {
          // The 2GIS call is optional; fall back to the local GeoNames lookup.
        }
        setBusy(false)
        const rad = Math.PI / 180
        const distance = (c: City) => {
          const a =
            Math.sin((((c.latitude ?? 0) - p.coords.latitude) * rad) / 2) ** 2 +
            Math.cos((c.latitude ?? 0) * rad) *
              Math.cos(p.coords.latitude * rad) *
              Math.sin((((c.longitude ?? 0) - p.coords.longitude) * rad) / 2) ** 2
          return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
        }
        const nearest = directory.data?.cities.filter(c=>c.latitude!==null && c.longitude!==null).reduce<City | undefined>(
          (best, c) => (!best || distance(c) < distance(best) ? c : best),
          undefined,
        )
        if (nearest && distance(nearest) < 30) setSuggest(nearest)
        else
          fail(t('catalog.geoNotFound'))
      },
      () => {
        setBusy(false)
        fail(t('catalog.geoFailed'))
      },
      { timeout: 10000, maximumAge: 300000 },
    )
  }
  return (
    <div className="stack">
        <h1>{t('catalog.title')}</h1>
        <p>{t('catalog.subtitle')}</p>
        <form
          className="row search-row"
          onSubmit={(e) => {
            e.preventDefault()
            setQ(search)
            setPage(1)
          }}
        >
          <label style={{ flex: 1 }}>
            {t('catalog.query')}
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              maxLength={160}
              inputMode="search"
              autoComplete="off"
              placeholder={t('catalog.queryPlaceholder')}
            />
          </label>
          <button>{t('catalog.search')}</button>
        </form>
        {directory.data ? (
          <section className="card stack">
            <CitySelect
              cities={directory.data.cities}
              value={city}
              onChange={choose}
            />
            <button className="soft" disabled={busy} onClick={locate}>
              {busy ? t('catalog.locating') : t('catalog.locate')}
            </button>
            {suggest && (
              <p>
                {t('catalog.nearest', { city: cityName(suggest, lang) })}{' '}
                <button onClick={() => choose(String(suggest.id))}>{t('catalog.choose')}</button>
              </p>
            )}
            <ErrorBox error={error} />
            <label>
              {t('catalog.category')}
              <select
                value={category}
                onChange={(e) => {
                  setCategory(e.target.value)
                  setPage(1)
                }}
              >
                <option value="">{t('catalog.allCategories')}</option>
                {directory.data.categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {categoryName(c, lang)}
                  </option>
                ))}
              </select>
            </label>
          </section>
        ) : (
          <Wait state={directory} />
        )}
        {!filterCity && !waitForDirectory && <p>{t('catalog.allKzNote')}</p>}
        {!state.data ? (
          <Wait state={state} />
        ) : !state.data.items.length ? (
          <Empty icon={<SearchX />}>{t('catalog.notFound')}</Empty>
        ) : (
          <>
            <p>{t('catalog.found', { n: state.data.total })}</p>
            <div className="catalog-grid">
              {state.data.items.map((s) => (
                <article className="card stack" key={s.id}>
                  <h2>{s.name}</h2>
                  <p className="entity-line">
                    <ProfileIcon name={s.business_name} kind="business" size="xs" />
                    {s.business_name}
                  </p>
                  <p>
                    {(() => {
                      const found = directory.data?.cities.find(
                        (c) => c.id === s.city_id,
                      )
                      return found ? cityName(found, lang) : t('catalog.cityUnknown')
                    })()}
                  </p>
                  <strong>
                    {money(s.price_kzt)} · {t('common.min', { n: s.duration_minutes })}
                  </strong>
                  <a className="link" href={'/company/' + s.slug}>
                    {t('company.profile')}
                  </a>
                  <a
                    className="button"
                    href={'/book/' + s.slug + '?service=' + s.id}
                  >
                    {t('catalog.selectTime')}
                  </a>
                </article>
              ))}
            </div>
          </>
        )}
        <div className="row">
          <button disabled={page === 1} onClick={() => setPage(page - 1)}>
            {t('common.back')}
          </button>
          <span>{t('catalog.page', { n: page })}</span>
          <button
            disabled={!state.data || page * 24 >= state.data.total}
            onClick={() => setPage(page + 1)}
          >
            {t('catalog.next')}
          </button>
        </div>
        <small>{t('catalog.credits')}</small>
    </div>
  )
}
export function DiscoverySettings() {
  const { t, lang } = useI18n()
  const [expanded, setExpanded] = useState(false)
  const directory = useData<Directory>('/public/directory')
  const settings = useData<{
    city_id: number | null
    categories: Record<string, string | null>
  }>('/admin/discovery')
  const services = useData<{ id: string; name: string }[]>('/admin/services')
  const [city, setCity] = useState<string>(),
    [categories, setCategories] = useState<Record<string, string>>({}),
    [message, setMessage] = useState(''),
    [error, fail] = useState(''),
    [busy, pending] = useState(false)
  async function save() {
    pending(true)
    fail('')
    setMessage('')
    try {
      await api('/admin/discovery', 'PUT', {
        city_id: Number(city ?? settings.data?.city_id),
        categories: Object.fromEntries(
          (services.data || []).map((s) => [
            s.id,
            categories[s.id] ?? settings.data?.categories[s.id] ?? 'other',
          ]),
        ),
      })
      settings.reload()
      setMessage(t('discover.saved'))
    } catch (e) {
      fail(issue(e))
    } finally {
      pending(false)
    }
  }
  return (
    <details
      className="card settings-card"
      onToggle={(e) => {
        const open = e.currentTarget.open
        setExpanded(open)
        if (open) {
          services.reload()
          settings.reload()
        }
      }}
    >
      <summary className="settings-summary">
        <span className="section-icon" aria-hidden="true">
          <Compass size={19} />
        </span>
        <span className="settings-summary-text">
          <strong>{t('discover.title')}</strong>
        </span>
        <ChevronDown className="settings-chevron" size={18} aria-hidden="true" />
      </summary>
      <div className="settings-body stack">
        {expanded &&
          (directory.data && settings.data && services.data ? (
            <div className="stack">
              <div className="fields fields-2">
                <CitySelect
                  cities={directory.data.cities}
                  value={city ?? String(settings.data.city_id || '')}
                  onChange={setCity}
                />
              </div>
              <div className="fields fields-2">
                {services.data.map((s) => (
                  <label key={s.id}>
                    {s.name}
                    <select
                      value={
                        categories[s.id] ??
                        settings.data?.categories[s.id] ??
                        'other'
                      }
                      onChange={(e) =>
                        setCategories({ ...categories, [s.id]: e.target.value })
                      }
                    >
                      {directory.data?.categories.map((c) => (
                        <option key={c.id} value={c.id}>
                          {categoryName(c, lang)}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>
              <button
                disabled={busy || !(city ?? settings.data.city_id)}
                onClick={save}
              >
                {t('discover.save')}
              </button>
              <ErrorBox error={error} />
              <p role="status">{message}</p>
            </div>
          ) : (
            <Wait
              state={
                [directory, settings, services].find((x) => x.error) || directory
              }
            />
          ))}
      </div>
    </details>
  )
}
