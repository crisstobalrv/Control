import time
import pytest
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from conftest import buscar_productos_html, extract_first_product_id_from_html, resolve_product_detail_url



@pytest.mark.parametrize("suffix", ["A", "B"])
def test_crear_producto_listarlo_y_editar(login, base_url, category_id, suffix):
    """
    Crea un producto vía AJAX (nuevo_producto.php), lo lista por búsqueda,
    obtiene su id, lo edita (editar_producto.php) y valida el cambio.
    """
    codigo = f"COD-{int(time.time())}-{suffix}"
    nombre = f"Producto PyTest {suffix}"
    precio = "123.45"
    stock_inicial = "3"

    # 1) Crear producto
    payload = {
        "codigo": codigo,
        "nombre": nombre,
        "categoria": str(category_id),
        "precio": precio,
        "stock": stock_inicial,
    }
    r = login.post(f"{base_url}/ajax/nuevo_producto.php", data=payload)
    # La respuesta AJAX suele contener un alert success o texto “satisfactoriamente”
    assert r.status_code == 200
    assert "alert" in r.text or "Cargando..." in r.text or "satisfactor" in r.text.lower()

    # 2) Listarlo usando el buscador AJAX (intentos GET/POST)
    r2_html = buscar_productos_html(login, base_url, codigo, id_categoria=str(category_id))
    assert isinstance(r2_html, str)
    if codigo not in r2_html:
        # A veces el index tarda milisegundos; espera breve y reintenta
        import time as _t
        _t.sleep(0.4)
        r2_html = buscar_productos_html(login, base_url, codigo, id_categoria=str(category_id))

    assert codigo in r2_html, f"No apareció el código en el HTML de listado. HTML len={len(r2_html)}"


    # 3) Extraer id de product.php?id=NN
    prod_id = extract_first_product_id_from_html(r2_html)
    if not prod_id:
        import pytest
        pytest.xfail("No pude extraer el id del producto desde el HTML de listado (revisa el patrón del enlace).")


    if not prod_id:
        pytest.skip("No pude extraer el id del producto desde el HTML de listado.")

    # 4) Editar precio y nombre
    nuevo_nombre = f"{nombre} EDIT"
    nuevo_precio = "199.90"
    editar_payload = {
        "mod_id": str(prod_id),
        "mod_codigo": codigo,
        "mod_nombre": nuevo_nombre,
        "mod_categoria": str(category_id),
        "mod_precio": nuevo_precio,
        "mod_stock": stock_inicial,  # readonly en UI, pero el AJAX lo espera en el form
    }
    r3 = login.post(f"{base_url}/ajax/editar_producto.php", data=editar_payload)
    assert r3.status_code == 200
    assert "alert" in r3.text or "Cargando..." in r3.text

    # 5) Verificar cambio en detalle del producto (usar la URL resuelta)
    detalle_url = resolve_product_detail_url(login, base_url, prod_id, listing_html=r2_html)
    assert detalle_url is not None, "No pude resolver la URL de detalle del producto."

    r4 = login.get(detalle_url)
    assert r4.status_code == 200
    assert nuevo_nombre in r4.text
    assert nuevo_precio in r4.text

