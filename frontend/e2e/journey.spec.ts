import { test, expect, type Page } from '@playwright/test'
import { randomUUID } from 'node:crypto'

const click = (p: Page, name: string) => p.getByRole('button', { name, exact: true }).first().click()
async function fits(p: Page) {
  expect(await p.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
    p.viewportSize()!.width,
  )
}
const snap = async (p: Page, name: string) => {
  await fits(p)
  if (process.env.SCREENSHOTS)
    await p.screenshot({ path: process.env.SCREENSHOTS + '/' + name + '.png', fullPage: true })
}
for (const width of [360, 1280]) {
  for (const cleaning of [true, false]) {
    const template = cleaning ? 'Клининг' : 'Барбершоп'
    test(template + ' ' + width, async ({ browser }) => {
      test.setTimeout(90000)
      const opts = { viewport: { width, height: 850 } }
      const p = await browser.newPage(opts)
      p.setDefaultTimeout(7800)
      const slug = 'studio-' + randomUUID(),
        secret = randomUUID(),
        employee = slug + '@example.com'
      const date = new Date(Date.now() + 29 * 3600000).toISOString().slice(0, 10)
      const name = cleaning ? 'Aq Taza' : 'Qala Barber'
      const prefix = (cleaning ? 'cleaning' : 'barber') + '-' + width
      await p.goto('/account')
      await p.getByRole('link', { name: 'Создать бизнес' }).click()
      await click(p, template)
      await p.locator('[name=business_name]').fill(name)
      await p.locator('[name=slug]').fill(slug)
      if (!cleaning) await p.locator('[name=address]').fill('Алматы, Демо 10')
      await p.locator('[name=name]').fill('Аружан')
      await p.locator('[name=email]').fill('a-' + employee)
      await p.locator('[name=password]').fill(secret)
      await fits(p)
      await click(p, 'Перейти к услугам')
      await expect(p.getByText(cleaning ? 'Уборка квартиры' : 'Стрижка', { exact: true })).toBeVisible()
      await snap(p, prefix + '-services')
      await click(p, 'Перейти к команде')
      await click(p, 'Добавить сотрудника')
      await p.locator('[name=name]').fill('Асқар')
      await p.locator('[name=email]').fill(employee)
      await p.locator('[name=password]').fill(secret)
      await fits(p)
      await click(p, 'Сохранить сотрудника')
      await expect(p.getByText('Асқар', { exact: true })).toBeVisible()
      if (!cleaning) {
        await click(p, 'Добавить сотрудника')
        await p.locator('[name=name]').fill('Айгерім')
        await p.locator('[name=email]').fill('second-' + employee)
        await p.locator('[name=password]').fill(secret)
        await click(p, 'Сохранить сотрудника')
        await expect(p.getByText('Айгерім', { exact: true })).toBeVisible()
      }
      await click(p, 'Открыть запись')
      const link = p.getByRole('link', { name: 'Открыть', exact: true })
      await expect(link).toHaveAttribute('href', '/book/' + slug)
      const c = await browser.newPage(opts)
      const tracked: string[] = []
      c.on('response', response => {
        if (response.url().endsWith('/analytics/events') && response.request().method() === 'POST'
            && response.ok()) tracked.push(response.request().postDataJSON().event)
      })
      c.setDefaultTimeout(7500)
      await c.goto((await link.getAttribute('href'))!)
      const choose = async () => {
        await c.getByRole('button', { name: cleaning ? /Уборка квартиры/ : /Стрижка/ }).click()
        await click(c, 'Продолжить')
        if (cleaning) await c.getByRole('button', { name: /Мытьё окон/ }).click()
        await click(c, 'Продолжить')
        await c.locator('input[type=date]').fill(date)
        await click(c, '10:00')
        await expect(
          c.getByText(cleaning ? '15 000 ₸' : '5 000 ₸', { exact: true }).last(),
        ).toBeVisible()
        await snap(c, prefix + '-slots')
        await click(c, 'Продолжить')
        if (cleaning) await c.getByLabel('Адрес выезда').fill('Алматы, Демо 17')
      }
      await choose()
      await click(c, 'Зарегистрироваться как клиент')
      await c.locator('[name=name]').fill('Данияр')
      await c.locator('[name=email]').fill('c-' + employee)
      await c.locator('[name=password]').fill(randomUUID())
      await click(c, 'Создать аккаунт')
      await click(c, 'Отправить заявку')
      await expect(c.getByText('Заявка отправлена')).toBeVisible()
      if (!cleaning) {
        // The first reservation occupies one barber. A second customer can still book the same time.
        const second = await browser.newPage(opts)
        await second.goto('/book/' + slug)
        await second.getByRole('button', { name: /Стрижка/ }).click()
        await click(second, 'Продолжить')
        await click(second, 'Продолжить')
        await second.locator('input[type=date]').fill(date)
        await click(second, '10:00')
        await click(second, 'Продолжить')
        await click(second, 'Зарегистрироваться как клиент')
        await second.locator('[name=name]').fill('Алихан')
        await second.locator('[name=email]').fill('guest-' + employee)
        await second.locator('[name=password]').fill(secret)
        await click(second, 'Создать аккаунт')
        await click(second, 'Отправить заявку')
        await expect(second.getByText('Заявка отправлена')).toBeVisible()
        await second.getByRole('link', { name: 'Мои записи' }).click()
        await click(second, 'Отменить запись')
        await expect(second.getByText('Отменено')).toBeVisible()
        await second.close()
      }
      await click(p, 'Записи')
      await click(p, 'Обновить')
      await click(p, 'Выбрать исполнителя')
      if (!cleaning) {
        await expect(p.locator('select option', { hasText: 'Айгерім' })).toHaveCount(1)
        await p.locator('select').selectOption({ label: 'Асқар' })
      }
      await click(p, 'Подтвердить')
      await expect(p.getByText('Подтверждена')).toBeVisible()
      await snap(p, prefix + '-admin')
      const staff = await browser.newPage(opts)
      staff.setDefaultTimeout(7500)
      await staff.goto('/account')
      await staff.locator('[name=email]').fill(employee)
      await staff.locator('[name=password]').fill(secret)
      await click(staff, 'Войти')
      await staff.locator('input[type=date]').fill(date)
      await expect(staff.getByText(cleaning ? 'Алматы, Демо 17' : 'Алматы, Демо 10')).toBeVisible()
      await click(staff, 'Начать работу')
      await expect(staff.getByText('В работе')).toBeVisible()
      await snap(staff, prefix + '-job')
      await click(staff, 'Завершить')
      await expect(staff.getByText('Завершено')).toBeVisible()
      await c.goto('/account')
      await expect(c.getByText('Завершено')).toBeVisible()
      await expect(c.getByText(/10:00–/)).toContainText(cleaning ? '12:00' : '10:45')
      await expect.poll(() => tracked).toEqual(['page_view', 'booking_started', 'user_active'])
      await p.reload()
      await click(p, 'Записи')
      await expect(p.getByText('Завершено')).toBeVisible()
      await staff.reload()
      await staff.locator('input[type=date]').fill(date)
      await expect(staff.getByText('Завершено')).toBeVisible()
      await c.goto('/book/' + slug)
      await choose()
      await click(c, 'Отправить заявку')
      await c.getByRole('link', { name: 'Мои записи' }).click()
      await click(c, 'Отменить запись')
      await expect(c.getByText('Отменено')).toBeVisible()
      await c.goto('/book/' + slug)
      await choose()
      await Promise.all([p.close(), staff.close(), c.close()])
    })
  }
}
