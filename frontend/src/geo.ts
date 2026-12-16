import type { Lang } from './i18n'

export type GeoCity = { id: number; name: string; region: string; aliases?: string }

// Переводы названий городов из справочника backend/app/data/kz_cities.csv (id совпадают).
const CITY_NAMES: Record<number, { kk: string; en: string }> = {
  1: { kk: 'Астана', en: 'Astana' },
  2: { kk: 'Алматы', en: 'Almaty' },
  3: { kk: 'Шымкент', en: 'Shymkent' },
  4: { kk: 'Семей', en: 'Semey' },
  5: { kk: 'Аягөз', en: 'Ayagoz' },
  6: { kk: 'Курчатов', en: 'Kurchatov' },
  7: { kk: 'Шар', en: 'Shar' },
  8: { kk: 'Көкшетау', en: 'Kokshetau' },
  9: { kk: 'Ақкөл', en: 'Akkol' },
  10: { kk: 'Атбасар', en: 'Atbasar' },
  11: { kk: 'Державинск', en: 'Derzhavinsk' },
  12: { kk: 'Ерейментау', en: 'Yereymentau' },
  13: { kk: 'Есіл', en: 'Esil' },
  14: { kk: 'Қосшы', en: 'Kosshy' },
  15: { kk: 'Макинск', en: 'Makinsk' },
  16: { kk: 'Степногорск', en: 'Stepnogorsk' },
  17: { kk: 'Степняк', en: 'Stepnyak' },
  18: { kk: 'Щучинск', en: 'Shchuchinsk' },
  19: { kk: 'Ақтөбе', en: 'Aktobe' },
  20: { kk: 'Алға', en: 'Alga' },
  21: { kk: 'Жем', en: 'Zhem' },
  22: { kk: 'Қандыағаш', en: 'Kandyagash' },
  23: { kk: 'Темір', en: 'Temir' },
  24: { kk: 'Хромтау', en: 'Khromtau' },
  25: { kk: 'Шалқар', en: 'Shalkar' },
  26: { kk: 'Ембі', en: 'Emba' },
  27: { kk: 'Қонаев', en: 'Konaev' },
  28: { kk: 'Алатау', en: 'Alatau' },
  29: { kk: 'Есік', en: 'Esik' },
  30: { kk: 'Қаскелең', en: 'Kaskelen' },
  31: { kk: 'Талғар', en: 'Talgar' },
  32: { kk: 'Атырау', en: 'Atyrau' },
  33: { kk: 'Құлсары', en: 'Kulsary' },
  34: { kk: 'Өскемен', en: 'Ust-Kamenogorsk' },
  35: { kk: 'Алтай', en: 'Altai' },
  36: { kk: 'Зайсан', en: 'Zaysan' },
  37: { kk: 'Риддер', en: 'Ridder' },
  38: { kk: 'Серебрянск', en: 'Serebryansk' },
  39: { kk: 'Шемонаиха', en: 'Shemonaikha' },
  40: { kk: 'Тараз', en: 'Taraz' },
  41: { kk: 'Жаңатас', en: 'Zhanatas' },
  42: { kk: 'Қаратау', en: 'Karatau' },
  43: { kk: 'Шу', en: 'Shu' },
  44: { kk: 'Талдықорған', en: 'Taldykorgan' },
  45: { kk: 'Жаркент', en: 'Zharkent' },
  46: { kk: 'Сарқан', en: 'Sarkand' },
  47: { kk: 'Текелі', en: 'Tekeli' },
  48: { kk: 'Үшарал', en: 'Usharal' },
  49: { kk: 'Үштөбе', en: 'Ushtobe' },
  50: { kk: 'Орал', en: 'Uralsk' },
  51: { kk: 'Ақсай', en: 'Aksay' },
  52: { kk: 'Қарағанды', en: 'Karaganda' },
  53: { kk: 'Абай', en: 'Abay' },
  54: { kk: 'Балқаш', en: 'Balkhash' },
  55: { kk: 'Қарқаралы', en: 'Karkaralinsk' },
  56: { kk: 'Приозёрск', en: 'Priozersk' },
  57: { kk: 'Саран', en: 'Saran' },
  58: { kk: 'Теміртау', en: 'Temirtau' },
  59: { kk: 'Шахтинск', en: 'Shakhtinsk' },
  60: { kk: 'Қостанай', en: 'Kostanay' },
  61: { kk: 'Арқалық', en: 'Arkalyk' },
  62: { kk: 'Жітіқара', en: 'Zhitikara' },
  63: { kk: 'Лисаковск', en: 'Lisakovsk' },
  64: { kk: 'Рудный', en: 'Rudny' },
  65: { kk: 'Тобыл', en: 'Tobyl' },
  66: { kk: 'Қызылорда', en: 'Kyzylorda' },
  67: { kk: 'Арал', en: 'Aralsk' },
  68: { kk: 'Байқоңыр', en: 'Baikonur' },
  69: { kk: 'Қазалы', en: 'Kazalinsk' },
  70: { kk: 'Ақтау', en: 'Aktau' },
  71: { kk: 'Жаңаөзен', en: 'Zhanaozen' },
  72: { kk: 'Форт-Шевченко', en: 'Fort-Shevchenko' },
  73: { kk: 'Павлодар', en: 'Pavlodar' },
  74: { kk: 'Ақсу', en: 'Aksu' },
  75: { kk: 'Екібастұз', en: 'Ekibastuz' },
  76: { kk: 'Петропавл', en: 'Petropavlovsk' },
  77: { kk: 'Булаев', en: 'Bulaevo' },
  78: { kk: 'Мамлютка', en: 'Mamlyutka' },
  79: { kk: 'Сергеевка', en: 'Sergeyevka' },
  80: { kk: 'Тайынша', en: 'Taiynsha' },
  81: { kk: 'Түркістан', en: 'Turkestan' },
  82: { kk: 'Арыс', en: 'Arys' },
  83: { kk: 'Жетісай', en: 'Zhetysai' },
  84: { kk: 'Кентау', en: 'Kentau' },
  85: { kk: 'Ленгер', en: 'Lenger' },
  86: { kk: 'Сарыағаш', en: 'Saryagash' },
  87: { kk: 'Шардара', en: 'Shardara' },
  88: { kk: 'Жезқазған', en: 'Zhezkazgan' },
  89: { kk: 'Қаражал', en: 'Karazhal' },
  90: { kk: 'Сәтбаев', en: 'Satpayev' },
}

// Переводы названий областей из kz_cities.csv (ключ — русское название).
const REGION_NAMES: Record<string, { kk: string; en: string }> = {
  'Города республиканского значения': {
    kk: 'Республикалық маңызы бар қалалар',
    en: 'Cities of republican significance',
  },
  'Абайская область': { kk: 'Абай облысы', en: 'Abai Region' },
  'Акмолинская область': { kk: 'Ақмола облысы', en: 'Akmola Region' },
  'Актюбинская область': { kk: 'Ақтөбе облысы', en: 'Aktobe Region' },
  'Алматинская область': { kk: 'Алматы облысы', en: 'Almaty Region' },
  'Атырауская область': { kk: 'Атырау облысы', en: 'Atyrau Region' },
  'Восточно-Казахстанская область': {
    kk: 'Шығыс Қазақстан облысы',
    en: 'East Kazakhstan Region',
  },
  'Жамбылская область': { kk: 'Жамбыл облысы', en: 'Zhambyl Region' },
  'Западно-Казахстанская область': {
    kk: 'Батыс Қазақстан облысы',
    en: 'West Kazakhstan Region',
  },
  'Карагандинская область': { kk: 'Қарағанды облысы', en: 'Karaganda Region' },
  'Костанайская область': { kk: 'Қостанай облысы', en: 'Kostanay Region' },
  'Кызылординская область': { kk: 'Қызылорда облысы', en: 'Kyzylorda Region' },
  'Мангистауская область': { kk: 'Маңғыстау облысы', en: 'Mangystau Region' },
  'Область Жетісу': { kk: 'Жетісу облысы', en: 'Zhetisu Region' },
  'Область Улытау': { kk: 'Ұлытау облысы', en: 'Ulytau Region' },
  'Павлодарская область': { kk: 'Павлодар облысы', en: 'Pavlodar Region' },
  'Северо-Казахстанская область': {
    kk: 'Солтүстік Қазақстан облысы',
    en: 'North Kazakhstan Region',
  },
  'Туркестанская область': { kk: 'Түркістан облысы', en: 'Turkistan Region' },
}

export function cityName(city: { id: number; name: string }, lang: Lang) {
  if (lang === 'ru') return city.name
  return CITY_NAMES[city.id]?.[lang] ?? city.name
}

export function regionName(region: string, lang: Lang) {
  if (lang === 'ru') return region
  return REGION_NAMES[region]?.[lang] ?? region
}

// Поиск города по названию и области на всех трёх языках.
export function cityMatches(city: GeoCity, query: string) {
  const q = query.trim().toLocaleLowerCase()
  if (!q) return true
  const names = [
    city.name,
    city.aliases ?? '',
    CITY_NAMES[city.id]?.kk ?? '',
    CITY_NAMES[city.id]?.en ?? '',
    city.region,
    regionName(city.region, 'kk'),
    regionName(city.region, 'en'),
  ]
  return names.some((n) => n.toLocaleLowerCase().includes(q))
}
