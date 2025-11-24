# tests/conftest.py
import os
import re
import pytest
import requests
from urllib.parse import urljoin


# ---------- util ----------

def _env(name, default=None):
    v = os.getenv(name, default)
    return v if (v is not None and str(v).strip() != "") else None

# ---------- fixtures base ----------

@pytest.fixture(scope="session")
def base_url():
    """
    URL base donde corre tu app bajo Apache/XAMPP.
    Ejemplos:
      http://localhost/Control
      http://localhost/simple_stock
      http://localhost
    """
    url = _env("BASE_URL", "http://localhost")
    return url.rstrip("/")

@pytest.fixture(scope="session")
def creds():
    """
    Credenciales de prueba. Define en variables de entorno:
      TEST_USER, TEST_PASS
    """
    user = _env("TEST_USER")
    pwd  = _env("TEST_PASS")
    return {"user": user, "pass": pwd}

@pytest.fixture()
def s():
    """Sesión HTTP (mantiene cookies tipo PHPSESSID)."""
    session = requests.Session()
    # timeouts por defecto para evitar cuelgues (connect, read)
    session.request = _with_default_timeout(session.request, timeout=8)
    return session

def _with_default_timeout(request_fn, timeout=8):
    """Inyecta timeout por defecto a requests.Session.request."""
    def wrapper(method, url, **kwargs):
        kwargs.setdefault("timeout", timeout)
        return request_fn(method, url, **kwargs)
    return wrapper

def assert_redirect_to_login(resp):
    # No seguir redirecciones para detectar 302
    assert resp.status_code in (301, 302, 303, 307, 308)
    loc = resp.headers.get("Location", "")
    assert "login.php" in loc or loc.endswith("/login.php")

@pytest.fixture()
def ensure_logged_out(s, base_url):
    # Intenta cerrar sesión para empezar “limpio”
    s.get(f"{base_url}/login.php?logout", allow_redirects=True)
    return s

@pytest.fixture()
def login(ensure_logged_out, base_url, creds):
    """
    Inicia sesión y retorna la sesión autenticada.
    Requiere TEST_USER y TEST_PASS definidos.
    """
    if not creds["user"] or not creds["pass"]:
        pytest.skip("Define TEST_USER y TEST_PASS para pruebas de login.")

    # Carga login para recoger cookies iniciales
    ensure_logged_out.get(f"{base_url}/login.php", allow_redirects=True)

    data = {
        "user_name": creds["user"],
        "user_password": creds["pass"],
        "login": "1",  # el form envía un botón llamado 'login'
    }
    # Login: esperamos redirección (Location relativa o absoluta)
    r = ensure_logged_out.post(f"{base_url}/login.php", data=data, allow_redirects=False)
    assert r.status_code in (302, 303)
    # cookie de sesión creada
    assert "PHPSESSID" in ensure_logged_out.cookies.get_dict()

    # La Location puede venir relativa: 'stock.php' o '../stock.php'
    location = r.headers.get("Location", "/")
    follow_url = urljoin(base_url + "/", location)
    ensure_logged_out.get(follow_url, allow_redirects=True)

    return ensure_logged_out

# ---------- helpers de parsing / ajax ----------

def extract_first_product_id_from_html(html):
    """
    Busca la primera coincidencia de product.php?id=123 (o producto.php?id=123) en el HTML.
    """
    m = re.search(r"(?:product|producto)\.php\?id=(\d+)", html, re.IGNORECASE)
    return int(m.group(1)) if m else None

def buscar_productos_html(sess, base_url, q, id_categoria=""):
    """
    Consulta ajax/buscar_productos.php de forma robusta:
      1) GET con q
      2) POST con q, action=ajax
      3) POST con q, id_categoria, action=ajax
      4) POST simulando cabecera de AJAX (X-Requested-With)
    Retorna el texto HTML (posiblemente vacío).
    """
    url = f"{base_url}/ajax/buscar_productos.php"
    last = None

    tries = [
        lambda: sess.get(url, params={"q": q}),
        lambda: sess.post(url, data={"q": q, "action": "ajax"}),
        lambda: sess.post(url, data={"q": q, "id_categoria": id_categoria, "action": "ajax"}),
        lambda: sess.post(url, data={"q": q, "id_categoria": id_categoria, "action": "ajax"},
                          headers={"X-Requested-With": "XMLHttpRequest"}),
    ]

    for call in tries:
        try:
            r = call()
            last = r
            if r.status_code == 200 and r.text and r.text.strip():
                return r.text
        except Exception:
            pass

    return last.text if (last and last.status_code == 200 and last.text) else ""

# ---------- datos de prueba ----------

@pytest.fixture()
def category_id():
    """
    ID de categoría a usar al crear productos.
    Si desconoces el ID, pasa TEST_CATEGORY_ID, ej. 1, 2, 12...
    """
    return int(_env("TEST_CATEGORY_ID", "1"))

def extract_first_product_href_from_html(html):
    """
    Devuelve el primer href relativo hacia el detalle del producto, ej:
      product.php?id=123
      producto.php?id=123
      ver_producto.php?id=123
    """
    m = re.search(
        r'href=[\'"]([^\'"]*(?:product|producto|ver[_-]?producto|detalle)\.php\?id=\d+)[\'"]',
        html, re.IGNORECASE
    )
    return m.group(1) if m else None

def resolve_product_detail_url(sess, base_url, prod_id, listing_html=None):
    """
    Intenta construir la URL de detalle del producto:
      1) Si hay HTML del listado, extrae el href real y lo usa.
      2) Si no, prueba endpoints comunes hasta que uno responda 200.
    """
    # 1) del listado
    if listing_html:
        href = extract_first_product_href_from_html(listing_html)
        if href:
            return urljoin(base_url + "/", href)

    # 2) brute-force rutas comunes
    candidates = [
        f"{base_url}/product.php?id={prod_id}",
        f"{base_url}/producto.php?id={prod_id}",
        f"{base_url}/ver_producto.php?id={prod_id}",
        f"{base_url}/detalle.php?id={prod_id}",
    ]
    for url in candidates:
        try:
            r = sess.get(url, allow_redirects=True)
            if r.status_code == 200:
                return url
        except Exception:
            pass
    return None

