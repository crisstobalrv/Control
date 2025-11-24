import { Page } from '@playwright/test';
import { test, expect } from './fixtures';

const BASE = 'http://localhost/control';

// Busca el id en la respuesta del AJAX de listado, por si hiciera falta navegar por URL
async function resolveProductId(page: Page, codigo: string): Promise<number | null> {
  const resp = await page.request.get(`${BASE}/ajax/buscar_productos.php`, {
    params: { q: codigo, action: 'ajax' },
  });
  if (resp.status() !== 200) return null;
  const html = await resp.text();

  let m = html.match(/producto\.php\?id=(\d+)/i); // tu HTML real
  if (m) return parseInt(m[1], 10);

  // Patrones alternativos por si cambian plantillas
  m = html.match(/product\.php\?id=(\d+)/i);
  if (m) return parseInt(m[1], 10);

  m = html.match(/data-id=["']?(\d+)["']?/i);
  if (m) return parseInt(m[1], 10);

  return null;
}

test.describe('Productos', () => {
  test.use({ storageState: 'storage/auth.json' });

  test('CP-004 Crear producto y listarlo + CP-005 Editar y validar en detalle', async ({ page }) => {
    await page.goto(`${BASE}/stock.php`);

    // Abrir modal "Agregar"
    await page.getByRole('button', { name: /agregar/i }).click();
    await expect(page.locator('#nuevoProducto')).toBeVisible();

    const codigo = 'COD-' + Date.now();
    const nombre = `Producto Playwright`;
    const precio = '123.45';
    const stock = '3';

    // Completar formulario
    await page.locator('#nuevoProducto #codigo').fill(codigo);
    await page.locator('#nuevoProducto #nombre').fill(nombre);
    await page.locator('#nuevoProducto #categoria').selectOption({ index: 1 });
    await page.locator('#nuevoProducto #precio').fill(precio);
    await page.locator('#nuevoProducto #stock').fill(stock);

    // Enviar
    await page.locator('#nuevoProducto #guardar_datos').click();
    await expect(page.locator('#resultados_ajax_productos .alert-success'))
      .toBeVisible({ timeout: 5000 })
      .catch(async () => {
        await expect(page.locator('#resultados_ajax_productos'))
          .toContainText(/(guardado|éxito|satisfactor)/i);
      });

    // Cerrar modal de forma robusta
    await page.locator('#nuevoProducto .modal-footer .btn-default').click().catch(async () => {
      await page.keyboard.press('Escape').catch(() => {});
    });
    await expect(page.locator('#nuevoProducto')).toBeHidden({ timeout: 4000 }).catch(() => {});

    // Buscar (dispara onkeyup y garantiza render)
    await page.type('#q', codigo, { delay: 40 });
    await page.press('#q', 'Enter').catch(() => {});

    // Seleccionar la "tarjeta" que contiene el código: .thumb con un .thumb-code:has-text(codigo)
    const card = page.locator('.thumb', {
      has: page.locator(`.thumb-code:has-text("${codigo}")`)
    }).first();

    await expect(card).toBeVisible({ timeout: 10000 });

    // El link al detalle está en <a class="thumbnail" href="producto.php?id=55">
    const thumbLink = card.locator('a.thumbnail');
    await expect(thumbLink).toBeVisible({ timeout: 5000 });

    const href = await thumbLink.getAttribute('href');
    expect(href).not.toBeNull();

    await thumbLink.click();
    await page.waitForURL(/(?:producto|product)\.php\?id=\d+/i);

    // El “Editar” es un <a> con href="#myModal2" (o data-target), no un <button>
    const editar = page.locator(
      'a[href="#myModal2"], [data-target="#myModal2"], a:has-text("Editar"), button:has-text("Editar")'
    ).first();

    // Asegura visibilidad y haz click
    await editar.scrollIntoViewIfNeeded().catch(() => {});
    await editar.click({ timeout: 5000 });
    await expect(page.locator('#myModal2')).toBeVisible();

    const nuevoNombre = `${nombre} EDIT`;
    const nuevoPrecio = '199.90';

    await page.locator('#myModal2 #mod_nombre').fill(nuevoNombre);
    await page.locator('#myModal2 #mod_precio').fill(nuevoPrecio);
    await page.locator('#myModal2 #actualizar_datos').click();

    // La página regresa a stock.php
    await page.waitForURL(/stock\.php/i, { timeout: 10_000 });

    // Rebuscar y validar que sigue apareciendo
    await page.type('#q', codigo, { delay: 40 });
    await page.press('#q', 'Enter').catch(() => {});
    await expect(page.locator('.thumb-code').filter({ hasText: codigo })).toBeVisible({ timeout: 10000 });

    // Re-entrar al detalle por URL segura (si el DOM cambiara)
    const prodId = await resolveProductId(page, codigo);
    expect(prodId).not.toBeNull();
    await page.goto(`${BASE}/producto.php?id=${prodId}`);

    await expect(page.getByText(nuevoNombre)).toBeVisible({ timeout: 5000 });
    await expect(page.getByText(/199\.90/)).toBeVisible({ timeout: 5000 });
  });
});
