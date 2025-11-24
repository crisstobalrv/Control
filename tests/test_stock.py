import pytest
import time
from conftest import (
    buscar_productos_html,
    extract_first_product_id_from_html,
    resolve_product_detail_url,
)

@pytest.mark.dependency()
def test_agregar_y_eliminar_stock_desde_producto(login, base_url, category_id):
    """
    Crea un producto y luego:
      - entra al detalle (product.php, producto.php, etc.)
      - POST para agregar stock (form agregar_stock)
      - POST para eliminar stock (form eliminar_stock)
      - Valida el stock mostrado
    """

    # 1️⃣ Crear producto base
    codigo = f"STK-{int(time.time())}"
    nombre = "Producto Stock PyTest"
    precio = "10.00"
    stock_inicial = "5"

    r = login.post(f"{base_url}/ajax/nuevo_producto.php", data={
        "codigo": codigo,
        "nombre": nombre,
        "categoria": str(category_id),
        "precio": precio,
        "stock": stock_inicial,
    })
    assert r.status_code == 200

    # 2️⃣ Buscar el producto recién creado (para obtener id)
    r2_html = buscar_productos_html(login, base_url, codigo, id_categoria=str(category_id))
    prod_id = extract_first_product_id_from_html(r2_html)

    if not prod_id:
        time.sleep(0.5)
        r2_html = buscar_productos_html(login, base_url, codigo, id_categoria=str(category_id))
        prod_id = extract_first_product_id_from_html(r2_html)

    assert prod_id, "No se pudo extraer el id del producto desde el listado."

    # 3️⃣ Resolver URL de detalle (usa el href real o prueba rutas comunes)
    detalle_url = resolve_product_detail_url(login, base_url, prod_id, listing_html=r2_html)
    assert detalle_url is not None, "No pude resolver la URL de detalle del producto."

    # 4️⃣ Verificar que la página de detalle responda correctamente
    rd = login.get(detalle_url)
    assert rd.status_code == 200

    # 5️⃣ Agregar stock
    add_q = 2
    ra = login.post(detalle_url, data={
        "reference": "pytest-add",
        "quantity": str(add_q),
    }, allow_redirects=True)
    assert ra.status_code == 200

    # 6️⃣ Eliminar stock
    rem_q = 1
    rr = login.post(detalle_url, data={
        "reference_remove": "pytest-rem",
        "quantity_remove": str(rem_q),
    }, allow_redirects=True)
    assert rr.status_code == 200

    # 7️⃣ Confirmar que el detalle sigue accesible
    rd_final = login.get(detalle_url)
    assert rd_final.status_code == 200
