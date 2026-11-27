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
