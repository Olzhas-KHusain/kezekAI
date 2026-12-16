import { test, expect } from '@playwright/test'

test('public pricing and consent before pilot submission', async ({page}) => {
  await page.setViewportSize({width: 375, height: 812})
  const events: string[] = []
  await page.route('**/api/v1/public/pricing/*', async route => {
    const request = route.request()
    const event = request.url().split('/').pop()!
    events.push(event === 'view' && request.postDataJSON().plan || event)
    if (event === 'leads') expect(request.postDataJSON()).toMatchObject({
      plan: 'Business', intent: 'pilot', team: 3, consent: true, test: true,
    })
    await route.fulfill({json: {status: event === 'leads' ? 'unavailable' : 'ok'}})
  })
  await page.goto('/pricing?test=1')
  for (const price of ['8 000','15 000','35 000'])
    await expect(page.getByText(price+' KZT')).toBeVisible()
  expect(await page.evaluate(() => document.body.scrollWidth)).toBeLessThanOrEqual(375)
  await page.getByRole('button',{name:'Запросить подключение пилота'}).nth(1).click()
  await page.getByLabel('Город').selectOption('almaty')
  await page.getByLabel('Тип бизнеса').selectOption('cleaning')
  await page.getByLabel('Роль').selectOption('owner')
  await page.getByLabel('Число сотрудников').fill('3')
  await page.getByLabel('Электронная почта').fill('test@example.com')
  const submit = page.getByRole('button',{name:'Отправить заявку'})
  await submit.click()
  expect(events).not.toContain('leads')
  await page.getByRole('checkbox').last().check()
  await submit.click()
  await expect(page.getByRole('status')).toContainText('недоступна')
  expect(events).toContain('Business')
  expect(events.filter(e => ['view','click','leads'].includes(e))).toEqual(['view','click','leads'])
})

test('email confirmation requires an explicit action and sends no view', async ({page}) => {
  const requests: string[] = []
  await page.route('**/api/v1/public/pricing/*', async route => {
    requests.push(route.request().url().split('/').pop()!)
    await route.fulfill({json:{status:'ok'}})
  })
  await page.goto('/pricing#confirm='+'a'.repeat(64))
  await expect(page.getByRole('button',{name:'Подтвердить заявку'})).toBeVisible()
  await expect(page).toHaveURL(/\/pricing$/)
  expect(requests).toEqual([])
  await page.getByRole('button',{name:'Подтвердить заявку'}).click()
  await expect(page.getByRole('status')).toContainText('Адрес подтверждён')
  expect(requests).toEqual(['confirm'])
})

test('closing the campaign while filling the form disables further requests', async ({page}) => {
  await page.route('**/api/v1/public/pricing/*', route =>
    route.fulfill({json: {status: route.request().url().endsWith('/leads') ? 'inactive' : 'ok'}}))
  await page.goto('/pricing')
  await page.getByRole('button', {name: 'Записаться на демо'}).first().click()
  await expect(page.locator('form select')).toHaveCount(3)
  for (const field of await page.locator('form select').all()) await field.selectOption({index: 1})
  await page.getByLabel('Число сотрудников').fill('2')
  await page.getByLabel('Электронная почта').fill('qa@example.com')
  await page.getByRole('checkbox').check()
  await page.getByRole('button', {name: 'Отправить заявку'}).click()
  await expect(page.locator('form')).toHaveCount(0)
  await expect(page.locator('.price-sheet button:enabled')).toHaveCount(0)
})
