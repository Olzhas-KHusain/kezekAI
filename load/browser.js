import { browser } from 'k6/browser';
import { check, sleep } from 'k6';

export const options = {
  scenarios: {
    ui: {
      executor: 'constant-vus',
      vus: 2,
      duration: '2m',
      options: { browser: { type: 'chromium' } },
    },
  },
};

const url = __ENV.PAGE_URL || 'https://dev.kezekai.kz';

export default async function () {
  const page = await browser.newPage();
  try {
    const res = await page.goto(url, { waitUntil: 'networkidle' });
    check(res, { 'status 200': (r) => r !== null && r.status() === 200 });
    await page.locator('body').click();
    sleep(3);
  } finally {
    await page.close();
  }
}
