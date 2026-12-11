# Test CORS (Laboratorium 7)

1. Terminal 1 – Django:
   ```
   python manage.py runserver 127.0.0.1:8000
   ```
2. Terminal 2 – serwer dla pliku testowego (inny port = inny origin):
   ```
   cd cors_test_page
   python -m http.server 5500 --bind 127.0.0.1
   ```
   (albo VS Code Live Server na porcie 5500)
3. Otwórz `http://127.0.0.1:5500/test-cors.html` i kliknij „Sprawdz CORS”.

Uwaga: otwieraj stronę pod `127.0.0.1`, nie `localhost` – `http://localhost:5500`
to inny origin niż `http://127.0.0.1:5500` i nie jest na liście dozwolonych.

- Origin dozwolony (`CORS_ALLOWED_ORIGINS` zawiera `http://127.0.0.1:5500`):
  wynik JSON, w Network nagłówek `Access-Control-Allow-Origin: http://127.0.0.1:5500`.
- Origin usunięty z listy (zakomentuj wpis i zrestartuj runserver):
  `TypeError: Failed to fetch`, w konsoli błąd „blocked by CORS policy”,
  a w Network status 200 bez nagłówka `Access-Control-Allow-Origin`.
