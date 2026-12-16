import type { Lang } from './i18n'

// Переводы категорий услуг из backend/app/discovery.py (CATEGORIES).
export const CATEGORY_NAMES: Record<string, Record<Lang, string>> = {
  beauty: { ru: 'Красота и уход', kk: 'Сұлулық және күтім', en: 'Beauty and care' },
  health: { ru: 'Здоровье', kk: 'Денсаулық', en: 'Health' },
  home: { ru: 'Дом и уборка', kk: 'Үй және тазалау', en: 'Home and cleaning' },
  auto: { ru: 'Авто', kk: 'Авто', en: 'Auto' },
  education: { ru: 'Обучение', kk: 'Оқыту', en: 'Education' },
  repair: { ru: 'Ремонт', kk: 'Жөндеу', en: 'Repair' },
  photo: { ru: 'Фото и видео', kk: 'Фото және бейне', en: 'Photo and video' },
  events: { ru: 'Мероприятия', kk: 'Іс-шаралар', en: 'Events' },
  pets: { ru: 'Животные', kk: 'Жануарлар', en: 'Pets' },
  other: { ru: 'Прочее', kk: 'Басқа', en: 'Other' },
}

export function categoryName(category: { id: string; name: string }, lang: Lang) {
  return CATEGORY_NAMES[category.id]?.[lang] ?? category.name
}
