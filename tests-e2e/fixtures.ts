import { test as base } from '@playwright/test';
import fs from 'fs';

type Fixtures = {
  authStorageState: string;
};

const USER = process.env.TEST_USER || 'admin';
const PASS = process.env.TEST_PASS || 'admin';

export const test = base.extend<Fixtures>({
  authStorageState: async ({ page, baseURL }, use) => {
    const storagePath = 'storage/auth.json';

    if (fs.existsSync(storagePath)) {
      await use(storagePath);
      return;
    }

    // Login
    await page.goto('/login.php');
    await page.getByPlaceholder('Usuario').fill(USER);
    await page.getByPlaceholder('Contraseña').fill(PASS);
    await page.getByRole('button', { name: /iniciar sesión/i }).click();

    // Aterriza en stock.php
    await page.waitForURL(/stock\.php/i);
    await page.context().storageState({ path: storagePath });

    await use(storagePath);
  },
});

// test con sesión por defecto
export const testAuth = base;
export const expect = base.expect;
