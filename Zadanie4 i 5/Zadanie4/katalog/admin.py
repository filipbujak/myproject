from django.contrib import admin
from .models import Produkcja


@admin.register(Produkcja)
class ProdukcjaAdmin(admin.ModelAdmin):
    list_display = (
        "tytul",
        "typ",
        "uniwersum",
        "rok_wydania",
        "data_premiery",
        "ocena",
        "status_produkcji",
        "czy_obejrzane",
        "data_aktualizacji",
    )
    list_filter = ("uniwersum", "typ", "status_produkcji", "czy_obejrzane")
    list_editable = ("data_premiery", "ocena", "status_produkcji", "czy_obejrzane")
    readonly_fields = ("data_aktualizacji",)
    search_fields = ("tytul", "gatunek")
    ordering = ("rok_wydania", "tytul")