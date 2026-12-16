import { test, expect } from '@playwright/test'
import { randomUUID } from 'node:crypto'

test('the first page is sign-in and the catalog is public at /catalog', async ({
  page,
}) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'С возвращением' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Найдите услугу рядом' })).toHaveCount(0)
  await page.goto('/catalog')
  await expect(page.getByRole('heading', { name: 'Найдите услугу рядом' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Войти' })).toHaveAttribute('href', '/')
})

test('unknown saved city falls back to the whole country', async ({ page }) => {
  await page.addInitScript(() =>
    localStorage.setItem('kezek-city-csv-v1', '999999'),
  )
  await page.goto('/catalog')
  await expect(page.getByRole('combobox').first()).toHaveValue('')
  await expect(page.getByRole('alert')).toHaveCount(0)
  await expect(
    page.getByText(/Показаны услуги по всему Казахстану/),
  ).toBeVisible()
  expect(
    await page.evaluate(() => localStorage.getItem('kezek-city-csv-v1')),
  ).toBe('')
  await expect(page.getByRole('link', { name: 'Добавить бизнес' })).toHaveAttribute(
    'href',
    '/setup',
  )
})

test('owner sees the account link instead of add-business', async ({ page }) => {
  const slug = 'audit-' + randomUUID()
  await page.goto('/setup')
  await page.getByRole('button', { name: 'Барбершоп' }).click()
  await page.locator('[name=business_name]').fill('Audit Studio')
  await page.locator('[name=slug]').fill(slug)
  await page.locator('[name=address]').fill('Алматы, Аудит 1')
  await page.locator('[name=name]').fill('Владелец')
  await page.locator('[name=email]').fill('a-' + slug + '@example.com')
  await page.locator('[name=password]').fill(randomUUID())
  await page.getByRole('button', { name: 'Перейти к услугам' }).click()
  await page.waitForURL('**/account')
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Найдите услугу рядом' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Добавить бизнес' })).toHaveCount(0)
  await page.getByRole('link', { name: 'Владелец' }).click()
  await expect(page).toHaveURL(/\/account$/)
  await expect(page.getByRole('heading', { name: 'Услуги' })).toBeVisible()
})

test('catalog is public and supports search and city selection at 360px', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 })
  await page.goto('/catalog')
  await expect(
    page.getByRole('heading', { name: 'Найдите услугу рядом' }),
  ).toBeVisible()
  await page.getByLabel('Поиск города').fill('Алматы')
  await expect(
    page
      .getByRole('combobox').first()
      .locator('option').filter({hasText:'Алматы'})
      .first(),
  ).toBeAttached()
  await page.getByRole('combobox').first().selectOption({
    label:
      (await page
        .getByRole('combobox').first()
        .locator('option').filter({hasText:'Алматы'})
        .first()
        .textContent()) || '',
  })
  await page
    .getByLabel('Услуга или заведение')
    .fill('nonexistent-very-specific-12345')
  await page.getByRole('button', { name: 'Найти', exact: true }).click()
  await expect(
    page.getByText('Услуги не найдены. Измените запрос или фильтры.'),
  ).toBeVisible()
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360)
  await page.reload()
  await expect(page.getByRole('combobox').first()).not.toHaveValue('')
})
