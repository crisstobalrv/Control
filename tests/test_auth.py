import pytest
import requests

def test_protegidas_piden_login_si_no_autenticado(s, base_url):
    # No seguir redirecciones para ver Location
    r = s.get(f"{base_url}/stock.php", allow_redirects=False)
    assert r.status_code in (301, 302, 303, 307, 308)
    assert "login.php" in r.headers.get("Location", "")

def test_login_invalido_da_error(s, base_url):
    # Intento con credenciales inválidas (la página debería mostrar un alert de error)
    data = {"user_name": "usuario_inexistente", "user_password": "mala", "login": "1"}
    r = s.post(f"{base_url}/login.php", data=data, allow_redirects=True)
    # Busca el bloque de alerta "Error!" que renderiza el login al fallar
    assert "Error!" in r.text or "alert-danger" in r.text

def test_login_ok_y_cookie_de_sesion(login, base_url):
    # Ya autenticado por el fixture 'login'
    r = login.get(f"{base_url}/stock.php", allow_redirects=True)
    assert r.status_code == 200
    # Debería aparecer el título Inventario
    assert "Inventario" in r.text or "<title>Inventario" in r.text
