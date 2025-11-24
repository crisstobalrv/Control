import { test, expect } from './fixtures';

test('CP-001 Acceso sin autenticación redirige a login', async ({ page }) => {
  await page.goto('control/stock.php');
  await expect(page).toHaveURL(/login\.php/i);
});

test('CP-002 Login inválido muestra error', async ({ page }) => {
  await page.goto('control/login.php');
  await page.locator('input[name="user_name"]').fill('usuario_inexistente');
  await page.locator('input[name="user_password"]').fill('mala');
  await page.getByRole('button', { name: /iniciar sesión/i }).click();
  await expect(page.getByText(/error!/i)).toBeVisible({ timeout: 3000 });
});

test('CP-003 Login válido aterriza en stock.php', async ({ page }) => {
  await page.goto('control/login.php');
  await page.locator('input[name="user_name"]').fill(process.env.TEST_USER || 'admin');
  await page.locator('input[name="user_password"]').fill(process.env.TEST_PASS || 'admin');
  await page.getByRole('button', { name: /iniciar sesión/i }).click();
  await page.waitForURL(/stock\.php/i);

  await expect(page).toHaveTitle(/Inventario/i);
});
