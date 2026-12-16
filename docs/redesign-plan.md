# Redesign plan — KezekAI

## Information architecture
- Top-level: Каталог, Чат, Аккаунт, Мои записи (admin), Выйти.
- Public: Каталог → Профиль компании → Запись.
- Authenticated admin: Панель → Услуги, Сотрудники, Клиенты, Записи, Настройки.
- Authenticated customer: Мои записи, Профиль клиента, Чат.
- Mobile: collapsible menu with clear active state.

## Design system
- Colors: keep brand green #103c34 and lime #d7f889; adjust muted text to #4a635c for AA; add neutral grays and state colors.
- Typography: Georgia for headings, system sans for body; scale 12/14/16/20/24/32/40.
- Spacing: 8px grid (4,8,12,16,24,32,48).
- Radius: 8/12/16.
- Shadows: subtle elevation.
- States: hover, focus, active, disabled, loading, error, empty, success.

## Priority changes
1. Design tokens + base styles.
2. Navigation header + mobile menu.
3. Common components (Button, Card, Input, Empty, Wait).
4. Catalog page.
5. Company profile + booking.
6. Admin dashboard.
7. Customer/employee pages.
8. Chat page.
9. Account settings.
10. Accessibility pass.
" 