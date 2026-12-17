import { test, expect } from '@playwright/test'
import { randomUUID } from 'node:crypto'

test('Восстановление пароля по коду из Telegram и смена пароля в кабинете', async ({ page }) => {
  test.setTimeout(60000)
  page.setDefaultTimeout(8000)
  const email = 'reset-' + randomUUID() + '@example.com'
  const oldPassword = 'Old' + randomUUID().slice(0, 8)
  const newPassword = 'New' + randomUUID().slice(0, 8)
  const click = (name: string) =>
    page.getByRole('button', { name, exact: true }).first().click()

  await page.goto('/account')
  await click('Зарегистрироваться как клиент')
  await page.locator('[name=name]').fill('Данияр')
  await page.locator('[name=email]').fill(email)
  await page.locator('[name=password]').fill(oldPassword)
  await click('Создать аккаунт')
  await expect(page.getByRole('button', { name: 'Выйти', exact: true })).toBeVisible()

  await click('Выйти')
  await page.getByRole('link', { name: 'Забыли пароль?' }).click()
  await page.locator('[name=email]').fill(email)
  await click('Получить код')
  await expect(page.getByRole('status')).toContainText('код уже отправлен')

  const apiBase = process.env.API_URL || 'http://localhost:8021/api/v1'
  const code = await page.evaluate(
    async ({ value, api }) => {
      const response = await fetch(api + '/auth/password/reset/test-code', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: value }),
      })
      if (!response.ok) throw new Error('test-code returned ' + response.status)
      return (await response.json()).code
    },
    { value: email, api: apiBase },
  )

  await page.locator('[name=code]').fill(code)
  await page.locator('[name=password]').fill(newPassword)
  await click('Сменить пароль')
  await expect(page.getByText('Пароль изменён. Войдите с новым паролем.')).toBeVisible()
  await page.getByRole('link', { name: 'Ко входу' }).click()

  await page.locator('[name=email]').fill(email)
  await page.locator('[name=password]').fill(newPassword)
  await click('Войти')
  await expect(page.getByRole('button', { name: 'Выйти', exact: true })).toBeVisible()

  await page.getByText('Пароль и безопасность').click()
  await page.locator('[name=current_password]').fill(newPassword)
  await page.locator('[name=new_password]').fill(oldPassword)
  await click('Сменить пароль')
  await expect(page.getByText('Пароль изменён', { exact: true })).toBeVisible()
})

test('TEST/SYNTHETIC · отказ аналитики не блокирует регистрацию', async ({ page }) => {
  const events: unknown[] = []
  await page.route('**/api/v1/analytics/events', route => {
    events.push(route.request().postDataJSON())
    return route.abort('failed')
  })
  await page.goto('/?utm_source=private-fixture&email=never-send#private')
  await page.getByRole('button', { name: 'Зарегистрироваться как клиент' }).click()
  await page.locator('[name=name]').fill('TEST')
  await page.locator('[name=email]').fill(randomUUID() + '@example.com')
  await page.locator('[name=password]').fill(randomUUID())
  await page.getByRole('button', { name: 'Создать аккаунт', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Выйти', exact: true })).toBeVisible()
  expect(events).toEqual([{ event: 'page_view', page: 'home', source: 'campaign',
    journey: expect.any(String) }])
})
