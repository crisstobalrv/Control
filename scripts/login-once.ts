import { chromium } from '@playwright/test';

(async () => {
  const BASE = 'http://localhost/control';
  const USER = process.env.TEST_USER || 'admin';
  const PASS = process.env.TEST_PASS || 'admin';

  const browser = await chromium.launch({ headless: false });
  const ctx = await browser.newContext();
  const page = await ctx.newPage();

  await page.goto(`${BASE}/login.php`);
  await page.locator('input[name="user_name"]').fill(USER);
  await page.locator('input[name="user_password"]').fill(PASS);
  await page.getByRole('button', { name: /iniciar sesión/i }).click();
  await page.waitForURL(/stock\.php/i);

  await ctx.storageState({ path: 'storage/auth.json' });
  await browser.close();
  console.log('✅ Sesión guardada en storage/auth.json');
})();
