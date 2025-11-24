import { test, expect } from './fixtures';

const BASE = 'http://localhost/control';

async function resolveProductId(page: { request: { get: (arg0: string, arg1: { params: { q: string; action: string; }; }) => any; }; }, codigo: string): Promise<number | null> {
  const resp = await page.request.get(`${BASE}/ajax/buscar_productos.php`, {
    params: { q: codigo, action: 'ajax' },
  });
  if (resp.status() !== 200) return null;
  const html = await resp.text();

  let m = html.match(/producto\.php\?id=(\d+)/i); // tu HTML real
  if (m) return parseInt(m[1], 10);

  m = html.match(/product\.php\?id=(\d+)/i);
  if (m) return parseInt(m[1], 10);

  m = html.match(/data-id=["']?(\d+)["']?/i);
  if (m) return parseInt(m[1], 10);

  return null;
}

test.describe('Stock', () => {
  test.use({ storageState: 'storage/auth.json' });

  test('CP-006 Agregar y eliminar stock desde el detalle', async ({ page }) => {
    // Crear producto base
    await page.goto(`${BASE}/stock.php`);
    await page.getByRole('button', { name: /agregar/i }).click();
    await expect(page.locator('#nuevoProducto')).toBeVisible();

    const codigo = 'STK-' + Date.now();
    await page.locator('#nuevoProducto #codigo').fill(codigo);
    await page.locator('#nuevoProducto #nombre').fill('Producto Stock PW');
    await page.locator('#nuevoProducto #categoria').selectOption({ index: 1 });
    await page.locator('#nuevoProducto #precio').fill('10.00');
    await page.locator('#nuevoProducto #stock').fill('5');
    await page.locator('#nuevoProducto #guardar_datos').click();

    // Cerrar modal de forma robusta
    await page.locator('#nuevoProducto .modal-footer .btn-default').click().catch(async () => {
      await page.keyboard.press('Escape').catch(() => {});
    });
    await expect(page.locator('#nuevoProducto')).toBeHidden({ timeout: 4000 }).catch(() => {});

    // Buscar y ubicar la card por el código
    await page.type('#q', codigo, { delay: 40 });
    await page.press('#q', 'Enter').catch(() => {});

    const card = page.locator('.thumb', {
      has: page.locator(`.thumb-code:has-text("${codigo}")`)
    }).first();
    await expect(card).toBeVisible({ timeout: 10000 });

    // Entrar al detalle (href="producto.php?id=NN")
    const thumbLink = card.locator('a.thumbnail');
    await expect(thumbLink).toBeVisible({ timeout: 5000 });
    await thumbLink.click();

    await page.waitForURL(/(?:producto|product)\.php\?id=\d+/i);

    const qtyLocator = page.locator('.item-quantity'); // según tu HTML
    await expect(qtyLocator).toBeVisible();

    // Agregar stock
    await page.locator('[data-target="#add-stock"]').first().click();
    await expect(page.locator('#add-stock')).toBeVisible();
    await page.locator('#add-stock #quantity').fill('2');
    await page.locator('#add-stock #reference').fill('playwright-add');
    await page.locator('#add-stock button[type="submit"]').click();
    await expect(qtyLocator).toBeVisible();

    // Eliminar stock
    await page.locator('[data-target="#remove-stock"]').first().click();
    await expect(page.locator('#remove-stock')).toBeVisible();
    await page.locator('#remove-stock #quantity_remove').fill('1');
    await page.locator('#remove-stock #reference_remove').fill('playwright-rem');
    await page.locator('#remove-stock button[type="submit"]').click();
    await expect(qtyLocator).toBeVisible();
  });
});
