from django.urls import path
from . import views

urlpatterns = [
    path("", views.strona_glowna, name="strona_glowna"),
    path("api/produkcje/", views.api_produkcje, name="api_produkcje"),
    path("api/produkcje/dodaj/", views.api_dodaj_produkcje, name="api_dodaj_produkcje"),
]