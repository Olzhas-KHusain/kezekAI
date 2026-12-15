import { expect, test } from '@playwright/test'

// Controlled network responses exercise conditions that are hard to time on a real API.
// The baseline and journey specs use real servers without intercepting requests.
test('Публичная запись • загрузка, повтор после ошибки и смена дня', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 })
  const path = '**/api/v1/public/businesses/test-states'
  const service = {
    id: '11111111-1111-4111-8111-111111111111',
    name: 'Стрижка', price_kzt: 5000, duration_minutes: 45, addons: [],
  }
  let unblock!: () => void
  const stalled = new Promise<void>((resolve) => { unblock = resolve })
  let retry = false
  await page.route(path, async (route) => {
    if (route.request().method() !== 'GET') return route.continue()
    if (!retry) {
      await stalled
      return route.abort('failed')
    }
    await route.fulfill({ json: {
      name: 'Qala', mode: 'at_business', address: 'Демо 10', services: [service],
    } })
  })
  const day = (n: number) => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10)
  let release!: () => void
  const oldResult = new Promise<void>((resolve) => { release = resolve })
  await page.route(path + '/availability?*', async (route) => {
    if (route.request().method() !== 'GET') return route.continue()
    const date = new URL(route.request().url()).searchParams.get('day')
    if (date === day(3)) await oldResult
    await route.fulfill({ json: {
      date, service_name: service.name, base_price_kzt: 5000, total_price_kzt: 5000,
      duration_minutes: 45, addons: [],
      slots: date === day(4) ? [] : [{ starts_at: date + 'T10:00:00+05:00' }],
    } })
  })
  await page.goto('/book/test-states')
  await expect(page.getByRole('status')).toBeVisible()
  unblock()
  await expect(page.getByRole('alert')).toContainText('Нет связи')
  retry = true
  await page.getByRole('button', { name: 'Повторить' }).click()
  await page.getByRole('button', { name: /Стрижка/ }).click()
  const next = page.getByRole('button', { name: 'Продолжить' })
  await next.click()
  await next.click()
  const date = page.locator('input[type=date]')
  await date.fill(day(2))
  const slot = page.getByRole('button', { name: '10:00' })
  await slot.click()
  await expect(next).toBeEnabled()
  const delayed = page.waitForRequest((r) => r.method() === 'GET' && r.url().includes(day(3)))
  await date.fill(day(3))
  await delayed
  await expect(next).toBeDisabled()
  await date.fill(day(4))
  await expect(page.getByText(/На этот день свободного времени нет/)).toBeVisible()
  const finished = page.waitForEvent('requestfinished', (r) => r.url().includes(day(3)))
  release()
  await finished
  await expect(next).toBeDisabled()
  await expect(slot).toHaveCount(0)
})
