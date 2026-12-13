"""
URLs públicas do marketplace.
"""
from django.urls import path
from apps.establishments.views import (
    HomePageView,
    EstablishmentListView,
    EstablishmentDetailView,
    SearchView,
    AutocompleteView,
    CategoryListView,
    CategoryDetailView,
    PromotionsListView,
    whatsapp_redirect,
)

app_name = "public"

urlpatterns = [
    # Homepage
    path("", HomePageView.as_view(), name="home"),
    
    # Lista de estabelecimentos
    path("estabelecimentos/", EstablishmentListView.as_view(), name="establishment_list"),
    path("estabelecimentos/<slug:slug>/", EstablishmentDetailView.as_view(), name="establishment_detail"),
    
    # Busca
    path("buscar/", EstablishmentListView.as_view(), name="search"),
    path("api/buscar/", SearchView.as_view(), name="api_search"),
    path("api/autocomplete/", AutocompleteView.as_view(), name="api_autocomplete"),
    
    # Categorias de estabelecimento
    path("categorias/", CategoryListView.as_view(), name="category_list"),
    path("categorias/<slug:slug>/", CategoryDetailView.as_view(), name="category_detail"),
    
    # Promoções
    path("promocoes/", PromotionsListView.as_view(), name="promotions_list"),
    
    # WhatsApp redirect
    path("whatsapp/<slug:establishment_slug>/", whatsapp_redirect, name="whatsapp_redirect"),
]