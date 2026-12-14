import { test, expect, type Page } from '@playwright/test'
import { randomUUID } from 'node:crypto'

const click = (p: Page, name: string) => p.getByRole('button', { name, exact: true }).first().click()

test('Freedom Pay: оплата до подтверждения (тестовый провайдер)', async ({ browser }) => {
  test.setTimeout(90000)
  const opts = { viewport: { width: 1280, height: 850 } }
  const p = await browser.newPage(opts)
  p.setDefaultTimeout(7800)
  const slug = 'pay-' + randomUUID(),
    secret = randomUUID(),
    employee = slug + '@example.com'
  const date = new Date(Date.now() + 29 * 3600000).toISOString().slice(0, 10)

  await p.goto('/account')
  await p.getByRole('link', { name: 'Создать бизнес' }).click()
  await click(p, 'Барбершоп')
  await p.locator('[name=business_name]').fill('Pay Studio')
  await p.locator('[name=slug]').fill(slug)
  await p.locator('[name=address]').fill('Алматы, Демо 10')
  await p.locator('[name=name]').fill('Аружан')
  await p.locator('[name=email]').fill('a-' + employee)
  await p.locator('[name=password]').fill(secret)
  await click(p, 'Перейти к услугам')
  await click(p, 'Перейти к команде')
  await click(p, 'Добавить сотрудника')
  await p.locator('[name=name]').fill('Асқар')
  await p.locator('[name=email]').fill(employee)
  await p.locator('[name=password]').fill(secret)
  await click(p, 'Сохранить сотрудника')
  await click(p, 'Открыть запись')

  // Merchant credentials are stored per business; the secret never comes back.
  await click(p, 'Оплата')
  await p.locator('[name=merchant_id]').fill('12345')
  await p.locator('[name=secret]').fill('local-test-merchant-secret')
  await click(p, 'Сохранить оплату')
  await expect(p.getByText('Подключение настроено')).toBeVisible()
  await expect(p.locator('[name=secret]')).toHaveValue('')

  // Full online payment for the default service.
  await click(p, 'Услуги')
  await click(p, 'Изменить')
  await p.locator('select[name=payment_mode]').selectOption('full')
  await click(p, 'Сохранить услугу')
  await expect(p.getByText('Полная оплата онлайн')).toBeVisible()

  const link = '/book/' + slug
  const c = await browser.newPage(opts)
  c.setDefaultTimeout(7500)
  await c.goto(link)
  await c.getByRole('button', { name: /Стрижка/ }).click()
  await click(c, 'Продолжить')
  await click(c, 'Продолжить')
  await c.locator('input[type=date]').fill(date)
  await click(c, '10:00')
  await click(c, 'Продолжить')
  await click(c, 'Зарегистрироваться как клиент')
  await c.locator('[name=name]').fill('Данияр')
  await c.locator('[name=email]').fill('c-' + employee)
  await c.locator('[name=password]').fill(randomUUID())
  await click(c, 'Создать аккаунт')
  await click(c, 'Отправить заявку')
  await expect(c.getByText('Заявка отправлена')).toBeVisible()
  await expect(c.getByText(/Нужна оплата 5\s000\s₸/)).toBeVisible()

  // The admin cannot confirm an unpaid booking.
  await click(p, 'Записи')
  await click(p, 'Обновить')
  await expect(p.getByText(/Ожидает оплаты 5\s000\s₸/)).toBeVisible()
  await expect(p.getByRole('button', { name: 'Выбрать исполнителя' })).toHaveCount(0)

  await c.getByRole('button', { name: /^Оплатить 5\s000/ }).click()
  await c.waitForURL(/\/pay\/[0-9a-f-]+$/)
  await expect(c.getByText('Симулятор оплаты')).toBeVisible()
  await click(c, 'Тест: оплатить')
  await expect(c.getByText('Тестовый платёж прошёл')).toBeVisible()
  await c.getByRole('link', { name: 'Мои записи' }).click()
  await expect(c.getByText(/Оплачено/)).toBeVisible()

  await click(p, 'Обновить')
  await expect(p.getByText(/Оплачено 5\s000\s₸/)).toBeVisible()
  await click(p, 'Выбрать исполнителя')
  await click(p, 'Подтвердить')
  await expect(p.getByText('Подтверждена')).toBeVisible()

  await Promise.all([p.close(), c.close()])
})
