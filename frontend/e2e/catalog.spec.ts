import { test, expect } from '@playwright/test'
test('catalog is public and supports search and city selection at 360px', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 })
  await page.goto('/')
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
