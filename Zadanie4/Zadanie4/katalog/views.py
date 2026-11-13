from django.http import JsonResponse
from django.shortcuts import render

from .models import Produkcja


def strona_glowna(request):
    return render(request, "katalog/index.html")


def api_produkcje(request):
    # 1. Zapytanie ORM: pobranie wszystkich rekordów z sortowaniem (order_by)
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

    # 3a. Zapytanie ORM: ograniczenie liczby wyników (wycinek [:3]) – TOP 3 najwyżej oceniane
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

    # 3b. Zapytanie ORM: pobranie pojedynczego rekordu (first()) – ostatnio zaktualizowana produkcja
    ostatnia_obj = Produkcja.objects.order_by("-data_aktualizacji").first()
    ostatnio_zaktualizowana = None
    if ostatnia_obj:
        ostatnio_zaktualizowana = {
            "id": ostatnia_obj.id,
            "tytul": ostatnia_obj.tytul,
            "status_produkcji": ostatnia_obj.get_status_produkcji_display(),
            "data_aktualizacji": ostatnia_obj.data_aktualizacji.strftime("%Y-%m-%d %H:%M"),
        }

    items = []
    for p in produkcje:
        items.append({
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
        })

    return JsonResponse({
        "liczba_wynikow": len(items),
        "ostatnio_zaktualizowana": ostatnio_zaktualizowana,
        "top_oceniane": top_oceniane,
        "items": items,
    })