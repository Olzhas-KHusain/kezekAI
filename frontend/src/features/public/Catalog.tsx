import { useEffect, useState } from 'react'
import { api, useData, money, issue, type User } from '../../api'
import { Brand, Wait, ErrorBox, Empty } from '../../components/Common'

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
  const [query, setQuery] = useState('')
  const matches = cities
    .filter((c) =>
      (c.name + ' ' + c.aliases)
        .toLocaleLowerCase()
        .includes(query.toLocaleLowerCase()),
    )
    .slice(0, 100)
  const selected = cities.find((c) => String(c.id) === value)
  return (
    <div className="stack">
      <label>
        Поиск города
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Название города или населённого пункта"
        />
      </label>
      <label>
        Город
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          <option value="">Весь Казахстан</option>
          {selected && !matches.includes(selected) && (
            <option value={selected.id}>{selected.name}</option>
          )}
          {matches.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name} · {c.region}
            </option>
          ))}
        </select>
      </label>
    </div>
  )
}
export function Catalog({ user }: { user?: User | null }) {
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
      fail('Геолокация недоступна. Выберите город вручную.')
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
          fail(
            'Рядом не найден населённый пункт Казахстана. Выберите город вручную.',
          )
      },
      () => {
        setBusy(false)
        fail('Не удалось определить город. Выберите его вручную.')
      },
      { timeout: 10000, maximumAge: 300000 },
    )
  }
  return (
    <>
      <header>
        <Brand />
        <nav className="row">
          {user ? (
            <a href="/account">{user.name}</a>
          ) : (
            <>
              <a href="/account">Личный кабинет</a>
              <a href="/setup">Добавить бизнес</a>
            </>
          )}
        </nav>
      </header>
      <main className="stack">
        <h1>Найдите услугу рядом</h1>
        <p>Выберите услугу и удобное время в заведениях KezekAI.</p>
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault()
            setQ(search)
            setPage(1)
          }}
        >
          <label style={{ flex: 1 }}>
            Услуга или заведение
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              maxLength={160}
              placeholder="Что вы ищете?"
            />
          </label>
          <button>Найти</button>
        </form>
        {directory.data ? (
          <section className="card stack">
            <CitySelect
              cities={directory.data.cities}
              value={city}
              onChange={choose}
            />
            <button className="soft" disabled={busy} onClick={locate}>
              {busy ? 'Определяем…' : 'Определить мой город'}
            </button>
            {suggest && (
              <p>
                Ближайший населённый пункт: {suggest.name}.{' '}
                <button onClick={() => choose(String(suggest.id))}>
                  Выбрать
                </button>
              </p>
            )}
            <ErrorBox error={error} />
            <label>
              Категория
              <select
                value={category}
                onChange={(e) => {
                  setCategory(e.target.value)
                  setPage(1)
                }}
              >
                <option value="">Все категории</option>
                {directory.data.categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
          </section>
        ) : (
          <Wait state={directory} />
        )}
        {!filterCity && !waitForDirectory && (
          <p>
            Показаны услуги по всему Казахстану. Выберите город, чтобы искать
            поблизости.
          </p>
        )}
        {!state.data ? (
          <Wait state={state} />
        ) : !state.data.items.length ? (
          <Empty>Услуги не найдены. Измените запрос или фильтры.</Empty>
        ) : (
          <>
            <p>Найдено услуг: {state.data.total}</p>
            <div className="catalog-grid">
              {state.data.items.map((s) => (
                <article className="card stack" key={s.id}>
                  <h2>{s.name}</h2>
                  <p>{s.business_name}</p>
                  <p>
                    {directory.data?.cities.find((c) => c.id === s.city_id)
                      ?.name || 'Город не указан'}
                  </p>
                  <strong>
                    {money(s.price_kzt)} · {s.duration_minutes} мин
                  </strong>
                  <a
                    className="button"
                    href={'/book/' + s.slug + '?service=' + s.id}
                  >
                    Выбрать время
                  </a>
                </article>
              ))}
            </div>
          </>
        )}
        <div className="row">
          <button disabled={page === 1} onClick={() => setPage(page - 1)}>
            Назад
          </button>
          <span>Страница {page}</span>
          <button
            disabled={!state.data || page * 24 >= state.data.total}
            onClick={() => setPage(page + 1)}
          >
            Далее
          </button>
        </div>
        <small>
          Города — справочник владельца KezekAI. Координаты сопоставленных городов:{' '}
          <a href="https://www.geonames.org/" target="_blank" rel="noreferrer">
            GeoNames
          </a>
          , CC BY 4.0. Геолокация предлагает ближайший населённый пункт;
          подтвердите выбор.
        </small>
      </main>
    </>
  )
}
export function DiscoverySettings() {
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
      setMessage('Данные каталога сохранены')
    } catch (e) {
      fail(issue(e))
    } finally {
      pending(false)
    }
  }
  return (
    <details
      className="card"
      onToggle={(e) => {
        const open = e.currentTarget.open
        setExpanded(open)
        if (open) {
          services.reload()
          settings.reload()
        }
      }}
    >
      <summary>Город и категории в общем каталоге</summary>
      {expanded &&
        (directory.data && settings.data && services.data ? (
          <div className="stack">
            <CitySelect
              cities={directory.data.cities}
              value={city ?? String(settings.data.city_id || '')}
              onChange={setCity}
            />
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
                      {c.name}
                    </option>
                  ))}
                </select>
              </label>
            ))}
            <button
              disabled={busy || !(city ?? settings.data.city_id)}
              onClick={save}
            >
              Сохранить для каталога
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
    </details>
  )
}
