import datetime
import json
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from .models import Produkcja


def produkcja_do_slownika(p):
    return {
        "id": p.id,
        "tytul": p.tytul,
        "typ": p.get_typ_display(),
        "rok_wydania": p.rok_wydania,
        "data_premiery": p.data_premiery.isoformat() if p.data_premiery else None,
        "gatunek": p.gatunek,
        "uniwersum": p.get_uniwersum_display(),
        "ocena": str(p.ocena) if p.ocena is not None else "Brak oceny",
        "status_produkcji": p.get_status_produkcji_display(),
        "czy_obejrzane": p.czy_obejrzane,
        "opis": p.opis,
    }


def strona_glowna(request):
    # Laboratorium 7: kilka rekordów renderowanych po stronie serwera –
    # szablon Django automatycznie escapuje {{ p.tytul }} i {{ p.opis }}.
    ostatnie = Produkcja.objects.order_by("-data_aktualizacji")[:3]
    return render(request, "katalog/index.html", {"ostatnie": ostatnie})


# ---------------------------------------------------------------------------
# Laboratorium 7 – endpoint testowy do sprawdzenia SOP/CORS (tylko odczyt)
# ---------------------------------------------------------------------------
@require_GET
def cors_test(request):
    return JsonResponse({
        "message": "Odpowiedz z Django",
        "status": "ok",
    })


def api_produkcje(request):
    # 1. Zapytanie ORM: pobranie wszystkich rekordów z sortowaniem
    sortowanie = request.GET.get("sort", "rok_wydania")
    dozwolone_sortowania = {
        "rok_wydania": ["rok_wydania", "tytul"],
        "-rok_wydania": ["-rok_wydania", "tytul"],
        "-ocena": ["-ocena", "tytul"],
        "tytul": ["tytul"],
        "-data_premiery": ["-data_premiery", "tytul"],
    }
    kolejnosc = dozwolone_sortowania.get(sortowanie, ["rok_wydania", "tytul"])
    produkcje = Produkcja.objects.all().order_by(*kolejnosc)

    # 2. Zapytania ORM: filtrowanie według wybranych pól (filter)
    szukaj = request.GET.get("szukaj", "").strip()
    if szukaj:
        produkcje = produkcje.filter(tytul__icontains=szukaj)

    uniwersum = request.GET.get("uniwersum")
    if uniwersum in dict(Produkcja.UNIWERSA):
        produkcje = produkcje.filter(uniwersum=uniwersum)

    typ = request.GET.get("typ")
    if typ in dict(Produkcja.TYPY):
        produkcje = produkcje.filter(typ=typ)

    status_produkcji = request.GET.get("status")
    if status_produkcji in dict(Produkcja.STATUSY):
        produkcje = produkcje.filter(status_produkcji=status_produkcji)

    obejrzane = request.GET.get("obejrzane")
    if obejrzane == "true":
        produkcje = produkcje.filter(czy_obejrzane=True)
    elif obejrzane == "false":
        produkcje = produkcje.filter(czy_obejrzane=False)

    # 3a. Zapytanie ORM: ograniczenie liczby wyników 
    top_3_qs = Produkcja.objects.filter(ocena__isnull=False).order_by("-ocena", "tytul")[:3]
    top_oceniane = [
        {
            "id": p.id,
            "tytul": p.tytul,
            "rok_wydania": p.rok_wydania,
            "ocena": str(p.ocena),
        }
        for p in top_3_qs
    ]

    # 3b. Zapytanie ORM: pobranie pojedynczego rekordu 
    ostatnia_obj = Produkcja.objects.order_by("-data_aktualizacji").first()
    ostatnio_zaktualizowana = None
    if ostatnia_obj:
        ostatnio_zaktualizowana = {
            "id": ostatnia_obj.id,
            "tytul": ostatnia_obj.tytul,
            "status_produkcji": ostatnia_obj.get_status_produkcji_display(),
            "data_aktualizacji": ostatnia_obj.data_aktualizacji.strftime("%Y-%m-%d %H:%M"),
        }

    items = [produkcja_do_slownika(p) for p in produkcje]

    return JsonResponse({
        "liczba_wynikow": len(items),
        "ostatnio_zaktualizowana": ostatnio_zaktualizowana,
        "top_oceniane": top_oceniane,
        "items": items,
    })


# ---------------------------------------------------------------------------
# Laboratorium 6 – widok Django obsługujący POST (endpoint API)
# ---------------------------------------------------------------------------

WYMAGANE_POLA = ["tytul", "typ", "rok_wydania", "gatunek", "uniwersum", "opis"]


def _blad(komunikat, bledy=None, status=400):
    return JsonResponse(
        {"ok": False, "error": komunikat, "bledy": bledy or {}},
        status=status,
    )


def _tekst(dane, pole, bledy, max_dl, wymagane=True):
    wartosc = dane.get(pole, "")
    if wartosc is None:
        wartosc = ""
    if not isinstance(wartosc, str):
        bledy[pole] = "Pole musi być tekstem."
        return None
    wartosc = wartosc.strip()
    if wymagane and not wartosc:
        bledy[pole] = "Pole nie może być puste."
    elif max_dl and len(wartosc) > max_dl:
        bledy[pole] = f"Maksymalna długość to {max_dl} znaków."
    return wartosc


@require_POST
def api_dodaj_produkcje(request):
    # 1. Odczyt treści żądania i dekodowanie JSON
    try:
        dane = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return _blad("Niepoprawny JSON.")

    if not isinstance(dane, dict):
        return _blad("Oczekiwano obiektu JSON.")

    # 2. Czy przesłano wszystkie wymagane pola
    brakujace = [pole for pole in WYMAGANE_POLA if pole not in dane]
    if brakujace:
        return _blad(
            "Brak wymaganych pól: " + ", ".join(brakujace) + ".",
            {pole: "To pole jest wymagane." for pole in brakujace},
        )

    bledy = {}

    # 3. Pola tekstowe – puste wartości i długość
    tytul = _tekst(dane, "tytul", bledy, 150)
    gatunek = _tekst(dane, "gatunek", bledy, 60)
    opis = _tekst(dane, "opis", bledy, 2000)

    # 4. Pola z listą dozwolonych wartości
    typ = dane.get("typ")
    if typ not in dict(Produkcja.TYPY):
        bledy["typ"] = "Niepoprawny typ produkcji."

    uniwersum = dane.get("uniwersum")
    if uniwersum not in dict(Produkcja.UNIWERSA):
        bledy["uniwersum"] = "Niepoprawne uniwersum."

    status_produkcji = dane.get("status_produkcji") or "wydana"
    if status_produkcji not in dict(Produkcja.STATUSY):
        bledy["status_produkcji"] = "Niepoprawny status produkcji."

    # 5. Rok wydania – liczba całkowita z sensownego zakresu
    rok_wydania = None
    try:
        rok_wydania = int(str(dane.get("rok_wydania")).strip())
        if not 1900 <= rok_wydania <= 2100:
            bledy["rok_wydania"] = "Rok musi być z zakresu 1900–2100."
    except (TypeError, ValueError):
        bledy["rok_wydania"] = "Rok musi być liczbą całkowitą."

    # 6. Data premiery (opcjonalna) – format RRRR-MM-DD
    data_premiery = None
    surowa_data = dane.get("data_premiery")
    if surowa_data not in (None, ""):
        try:
            data_premiery = datetime.date.fromisoformat(str(surowa_data))
        except ValueError:
            bledy["data_premiery"] = "Data musi mieć format RRRR-MM-DD."

    # 7. Ocena (opcjonalna) – liczba 1.0–10.0
    ocena = None
    surowa_ocena = dane.get("ocena")
    if surowa_ocena not in (None, ""):
        try:
            ocena = Decimal(str(surowa_ocena).replace(",", ".")).quantize(Decimal("0.1"))
            if not Decimal("1.0") <= ocena <= Decimal("10.0"):
                bledy["ocena"] = "Ocena musi być z zakresu 1.0–10.0."
        except InvalidOperation:
            bledy["ocena"] = "Ocena musi być liczbą."

    # 8. Obejrzane – wartość logiczna
    czy_obejrzane = dane.get("czy_obejrzane", False)
    if czy_obejrzane in ("on", "true", "1", 1):
        czy_obejrzane = True
    elif czy_obejrzane in ("", "false", "0", 0, None):
        czy_obejrzane = False
    if not isinstance(czy_obejrzane, bool):
        bledy["czy_obejrzane"] = "Niepoprawna wartość pola Obejrzane."

    if bledy:
        return _blad("Popraw błędy w formularzu.", bledy)

    # 9. Utworzenie rekordu przez ORM (z dodatkową walidacją modelu)
    produkcja = Produkcja(
        tytul=tytul,
        typ=typ,
        rok_wydania=rok_wydania,
        gatunek=gatunek,
        uniwersum=uniwersum,
        opis=opis,
        data_premiery=data_premiery,
        ocena=ocena,
        status_produkcji=status_produkcji,
        czy_obejrzane=czy_obejrzane,
    )
    try:
        produkcja.full_clean()
        produkcja.save()
    except ValidationError as e:
        return _blad(
            "Dane nie przeszły walidacji modelu.",
            {pole: " ".join(lista) for pole, lista in e.message_dict.items()},
        )
    except DatabaseError:
        return _blad("Nie udało się zapisać rekordu w bazie.", status=500)

    return JsonResponse(
        {"ok": True, "message": "Dodano produkcję.", "item": produkcja_do_slownika(produkcja)},
        status=201,
    )
