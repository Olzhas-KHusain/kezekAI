import { test, expect } from '@playwright/test'
import { randomUUID } from 'node:crypto'

test('Отзыв о KezekAI сохраняется после ошибки и отправляется повторно', async ({ page }) => {
  await page.goto('/account')
  await page.getByRole('button', { name: 'Зарегистрироваться как клиент' }).click()
  await page.locator('[name=name]').fill('Тест')
  await page.locator('[name=email]').fill(randomUUID() + '@example.com')
  await page.locator('[name=password]').fill(randomUUID())
  await page.getByRole('button', { name: 'Создать аккаунт' }).click()
  await page.getByText('Отзыв о KezekAI', { exact: true }).click({ timeout: 8000 })
  const description = page.getByLabel('Описание отзыва')
  const send = page.getByRole('button', { name: 'Отправить отзыв' })
  await expect(send).toBeDisabled()
  await page.getByLabel('Категория отзыва').selectOption('booking')
  await description.fill('Синтетическая проверка записи')
  await page.route('**/api/v1/feedback', route => route.abort(), { times: 1 })
  await send.click()
  await expect(page.getByRole('alert')).toBeVisible()
  await expect(description).toHaveValue('Синтетическая проверка записи')
  await send.click()
  await expect(page.getByText(/Отзыв принят.*[0-9a-f-]{36}/)).toBeVisible()
  await expect(description).toHaveValue('')
})
