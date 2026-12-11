from django.db import models


class Produkcja(models.Model):
    TYPY = [
        ("film", "Film"),
        ("serial", "Serial"),
        ("special", "Special"),
    ]
    UNIWERSA = [
        ("mcu", "MCU"),
        ("fox", "Fox"),
        ("sony", "Sony"),
        ("inne", "Inne"),
    ]
    STATUSY = [
        ("wydana", "Wydana"),
        ("w_produkcji", "W produkcji"),
        ("zapowiedziana", "Zapowiedziana"),
    ]

    tytul = models.CharField(max_length=150, verbose_name="Tytuł")
    typ = models.CharField(max_length=10, choices=TYPY, verbose_name="Typ")
    rok_wydania = models.IntegerField(verbose_name="Rok wydania")
    gatunek = models.CharField(max_length=60, verbose_name="Gatunek")
    uniwersum = models.CharField(max_length=10, choices=UNIWERSA, verbose_name="Uniwersum")
    opis = models.TextField(verbose_name="Opis")

    # Nowe pola (Laboratorium 5)
    data_premiery = models.DateField(
        null=True,
        blank=True,
        verbose_name="Data premiery",
    )
    ocena = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        null=True,
        blank=True,
        verbose_name="Ocena (1.0 - 10.0)",
    )
    status_produkcji = models.CharField(
        max_length=15,
        choices=STATUSY,
        default="wydana",
        verbose_name="Status produkcji",
    )
    czy_obejrzane = models.BooleanField(
        default=False,
        verbose_name="Obejrzane",
    )
    data_aktualizacji = models.DateTimeField(
        auto_now=True,
        verbose_name="Data aktualizacji",
    )

    class Meta:
        verbose_name = "Produkcja"
        verbose_name_plural = "Produkcje"
        ordering = ["rok_wydania", "tytul"]

    def __str__(self):
        return f"{self.tytul} ({self.rok_wydania}) - {self.get_status_produkcji_display()}"