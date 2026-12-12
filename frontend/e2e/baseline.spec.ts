import { test, expect, type Page } from '@playwright/test'
import { randomUUID } from 'node:crypto'

test('booking through three independent sessions', async ({browser,page}) => {
  const click = (p:Page, name:string) => p.getByRole('button',{name, exact:true}).first().click({timeout:5000})
  const login = async (role:string) => {
    const p = await browser.newPage()
    await p.goto('/')
    await p.locator('[type=email]').fill(process.env['SEED_'+role+'_EMAIL']!)
    await p.locator('[type=password]').fill(process.env['SEED_'+role+'_PASSWORD']!)
    await click(p,'Войти')
    return p
  }
  const date = new Date(Date.now()+5*3600000+86400000)
  if (!date.getUTCDay()) date.setUTCDate(date.getUTCDate()+1)
  await page.goto('/book/baseline')
  await page.locator('input[type=date]').fill(date.toISOString().slice(0,10))
  await page.getByRole('button',{name:/^\d\d:\d\d$/}).first().click({timeout:6000})
  await click(page,'Продолжить')
  await click(page,'Создать')
  await page.getByPlaceholder('Имя и фамилия').fill('Аружан')
  await page.locator('[type=email]').fill(randomUUID()+'@example.com')
  await page.locator('[type=password]').fill(randomUUID())
  await click(page,'Создать аккаунт')
  const sent = page.waitForResponse(r=>r.url().endsWith('/bookings') && r.request().method()==='POST')
  await click(page,'Продолжить')
  expect((await sent).status()).toBe(201)
  const admin = await login('ADMIN')
  await click(admin,'Все записи')
  const confirmed = admin.waitForResponse(r=>r.url().endsWith('/confirm') && r.request().method()==='POST')
  await admin.getByRole('button',{name:'Подтвердить'}).last().click()
  expect((await confirmed).ok()).toBeTruthy()
  const staff = await login('EMPLOYEE')
  for(const action of ['Начать работу','Завершить']){
    const res = staff.waitForResponse(r=>r.url().endsWith('/status') && r.request().method()==='POST')
    await click(staff,action)
    expect((await res).ok()).toBeTruthy()
  }
  await page.goto('/')
  await expect(page.getByText(/Заверш|Выполн/).first()).toBeVisible()
  await admin.close()
  await staff.close()
})
