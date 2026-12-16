import { expect, test } from '@playwright/test'

const titles = { ru: 'Тарифы', kk: 'Тарифтер', en: 'Pricing' }
const actions = { ru: 'Посмотреть тарифы', kk: 'Тарифтерді көру', en: 'View pricing' }
for (const lang of Object.keys(titles) as (keyof typeof titles)[])
  for (const theme of ['light', 'dark'])
    for (const width of [390, 1440])
      test(`pricing navigation ${lang} ${theme} ${width}`, async ({ page }) => {
        await page.setViewportSize({ width, height: 844 })
        await page.addInitScript(({ lang, theme }) => {
          localStorage.setItem('kezekai-lang', lang)
          localStorage.setItem('kezekai-theme', theme)
        }, { lang, theme })
        const title = titles[lang]
        let role = ''
        await page.route('**/api/v1/**', route => {
          const path = new URL(route.request().url()).pathname
          if (path.endsWith('/auth/me'))
            return role ? route.fulfill({ json: { name: 'QA', role } }) : route.fulfill({ status: 401 })
          if (path.endsWith('/pricing/view')) return route.fulfill({ json: { status: 'inactive' } })
          if (path.endsWith('/directory')) return route.fulfill({ json: { cities: [], categories: [] } })
          return route.fulfill({ json: { items: [], total: 0 } })
        })
        for (const visitor of ['admin', 'employee', 'customer', 'guest', 'login']) {
          role = ['guest', 'login'].includes(visitor) ? '' : visitor
          await page.goto(visitor === 'login' ? '/' : '/catalog')
          const login = visitor === 'login'
          const link = page.getByRole('link', { name: login ? actions[lang] : title, exact: true })
          await expect(page.locator('a[href="/pricing"]')).toHaveCount(1)
          if (login) {
            await expect(link).toBeVisible({ timeout: 2500 })
            const setup = await page.locator('a[href="/setup"]').boundingBox()
            const pricing = await link.boundingBox()
            expect(pricing!.y).toBeGreaterThanOrEqual(setup!.y + setup!.height)
            expect(pricing!.width).toBeCloseTo(setup!.width, 0)
            expect(pricing!.height).toBeGreaterThanOrEqual(48)
            await link.evaluate(a => a.scrollIntoView({ block: 'center' }))
          }
          await expect(link).toBeInViewport({ ratio: 1, timeout: 2500 })
          await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
          expect(await link.evaluate(a => a.scrollWidth <= a.clientWidth)).toBe(true)
          await link.click()
          await expect(page).toHaveURL(/\/pricing$/)
          await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible()
          await expect(page.locator('.price-sheet button').first()).toBeDisabled()
        }
      })
