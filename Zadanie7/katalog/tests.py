import json

from django.test import Client, TestCase
from django.urls import reverse

from .models import Produkcja


POPRAWNE_DANE = {
    "tytul": "Thunderbolts*",
    "typ": "film",
    "rok_wydania": "2025",
    "gatunek": "Akcja",
    "uniwersum": "mcu",
    "opis": "Drużyna antybohaterów na zlecenie rządu.",
    "data_premiery": "2025-05-02",
    "ocena": "7.5",
    "status_produkcji": "wydana",
    "czy_obejrzane": True,
}


class DodawanieProdukcjiTests(TestCase):
    def setUp(self):
        self.url = reverse("api_dodaj_produkcje")
        # enforce_csrf_checks=True – klient testowy domyślnie pomija CSRF
        self.client = Client(enforce_csrf_checks=True)

    def _token(self):
        """Pobiera stronę główną, żeby Django ustawiło ciasteczko csrftoken."""
        self.client.get(reverse("strona_glowna"))
        return self.client.cookies["csrftoken"].value

    def _post(self, body, token=True):
        naglowki = {"HTTP_X_CSRFTOKEN": self._token()} if token else {}
        return self.client.post(
            self.url, data=body, content_type="application/json", **naglowki
        )

    # 1. Poprawne dane – rekord zostaje zapisany
    def test_poprawne_dane(self):
        r = self._post(json.dumps(POPRAWNE_DANE))
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.json()["ok"])
        self.assertTrue(Produkcja.objects.filter(tytul="Thunderbolts*").exists())

    # 2. Brak wymaganego pola – błąd walidacji
    def test_brak_wymaganego_pola(self):
        dane = dict(POPRAWNE_DANE)
        del dane["tytul"]
        r = self._post(json.dumps(dane))
        self.assertEqual(r.status_code, 400)
        self.assertIn("tytul", r.json()["bledy"])
        self.assertEqual(Produkcja.objects.count(), 0)

    def test_puste_pole(self):
        r = self._post(json.dumps({**POPRAWNE_DANE, "gatunek": "   "}))
        self.assertEqual(r.status_code, 400)
        self.assertIn("gatunek", r.json()["bledy"])

    # 3. Niepoprawny JSON lub błędne dane
    def test_niepoprawny_json(self):
        r = self._post("{to nie jest json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"], "Niepoprawny JSON.")

    def test_bledne_dane(self):
        r = self._post(json.dumps({
            **POPRAWNE_DANE,
            "rok_wydania": "abc",
            "ocena": "11",
            "typ": "gra",
            "tytul": "x" * 151,
        }))
        self.assertEqual(r.status_code, 400)
        bledy = r.json()["bledy"]
        for pole in ("rok_wydania", "ocena", "typ", "tytul"):
            self.assertIn(pole, bledy)

    # 4. Brak lub błędny token CSRF – Django odrzuca żądanie
    def test_brak_tokenu_csrf(self):
        r = self._post(json.dumps(POPRAWNE_DANE), token=False)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(Produkcja.objects.count(), 0)

    def test_bledny_token_csrf(self):
        self._token()
        r = self.client.post(
            self.url,
            data=json.dumps(POPRAWNE_DANE),
            content_type="application/json",
            HTTP_X_CSRFTOKEN="zly-token",
        )
        self.assertEqual(r.status_code, 403)

    # Widok przyjmuje tylko POST
    def test_tylko_post(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 405)


# ---------------------------------------------------------------------------
# Laboratorium 7 – testy bezpieczeństwa: XSS, CSRF, CORS, cookie
# ---------------------------------------------------------------------------
from django.conf import settings
from django.test import override_settings

XSS = "<script>alert('XSS')</script>"


class XSSTests(TestCase):
    def setUp(self):
        Produkcja.objects.create(
            tytul=XSS, typ="film", rok_wydania=2025, gatunek="Test",
            uniwersum="mcu", opis=XSS,
        )

    def test_szablon_escapuje_dane(self):
        r = self.client.get(reverse("strona_glowna"))
        html = r.content.decode()
        self.assertNotIn(XSS, html)
        self.assertIn("&lt;script&gt;alert(&#x27;XSS&#x27;)&lt;/script&gt;", html)

    def test_api_zwraca_dane_jako_tekst_json(self):
        r = self.client.get(reverse("api_produkcje"))
        self.assertEqual(r["Content-Type"], "application/json")
        self.assertEqual(r.json()["items"][0]["tytul"], XSS)

    def test_szablon_bez_innerhtml_i_safe(self):
        r = self.client.get(reverse("strona_glowna"))
        html = r.content.decode()
        self.assertNotIn(".innerHTML", html)
        self.assertIn("textContent", html)


class CSRFKonfiguracjaTests(TestCase):
    def test_middleware_csrf_wlaczony(self):
        self.assertIn("django.middleware.csrf.CsrfViewMiddleware", settings.MIDDLEWARE)

    def test_formularz_zawiera_token(self):
        r = self.client.get(reverse("strona_glowna"))
        self.assertContains(r, 'name="csrfmiddlewaretoken"')

    def test_widok_nie_jest_csrf_exempt(self):
        from .views import api_dodaj_produkcje
        self.assertFalse(getattr(api_dodaj_produkcje, "csrf_exempt", False))


class CORSTests(TestCase):
    url = "/api/cors-test/"

    def test_endpoint_zwraca_json(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"message": "Odpowiedz z Django", "status": "ok"})

    def test_endpoint_tylko_do_odczytu(self):
        self.assertEqual(self.client.post(self.url).status_code, 405)

    def test_dozwolony_origin(self):
        r = self.client.get(self.url, HTTP_ORIGIN="http://127.0.0.1:5500")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Access-Control-Allow-Origin"], "http://127.0.0.1:5500")
        self.assertNotIn("Access-Control-Allow-Credentials", r)

    def test_niedozwolony_origin(self):
        r = self.client.get(self.url, HTTP_ORIGIN="http://evil.example")
        # serwer i tak odpowiada 200 – to przeglądarka blokuje odczyt
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("Access-Control-Allow-Origin", r)

    def test_localhost_to_inny_origin(self):
        r = self.client.get(self.url, HTTP_ORIGIN="http://localhost:5500")
        self.assertNotIn("Access-Control-Allow-Origin", r)

    @override_settings(CORS_ALLOWED_ORIGINS=[])
    def test_po_usunieciu_originu_brak_naglowka(self):
        r = self.client.get(self.url, HTTP_ORIGIN="http://127.0.0.1:5500")
        self.assertNotIn("Access-Control-Allow-Origin", r)

    def test_preflight_options(self):
        r = self.client.options(
            self.url,
            HTTP_ORIGIN="http://127.0.0.1:5500",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Access-Control-Allow-Origin"], "http://127.0.0.1:5500")

    def test_strona_html_bez_naglowkow_cors(self):
        r = self.client.get("/", HTTP_ORIGIN="http://127.0.0.1:5500")
        self.assertNotIn("Access-Control-Allow-Origin", r)

    def test_cors_nie_omija_csrf(self):
        c = Client(enforce_csrf_checks=True)
        r = c.post(
            reverse("api_dodaj_produkcje"),
            data=json.dumps(POPRAWNE_DANE),
            content_type="application/json",
            HTTP_ORIGIN="http://127.0.0.1:5500",
        )
        self.assertEqual(r.status_code, 403)
        self.assertEqual(Produkcja.objects.count(), 0)


class CookieTests(TestCase):
    def test_ustawienia_sesji(self):
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)
        self.assertEqual(settings.SESSION_COOKIE_SAMESITE, "Lax")
        # lokalnie (HTTP, DJANGO_DEBUG=1) Secure wyłączone, na HTTPS (DJANGO_DEBUG=0) włączone
        # (test runner wymusza DEBUG=False, więc sprawdzamy zmienną środowiskową)
        import os
        produkcja = os.environ.get("DJANGO_DEBUG", "1") != "1"
        self.assertEqual(settings.SESSION_COOKIE_SECURE, produkcja)
        self.assertEqual(settings.CSRF_COOKIE_SECURE, produkcja)

    def test_cookie_csrf_samesite_lax(self):
        r = self.client.get(reverse("strona_glowna"))
        self.assertEqual(r.cookies["csrftoken"]["samesite"], "Lax")
