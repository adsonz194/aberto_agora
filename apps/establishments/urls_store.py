"""
URLs das páginas públicas dos estabelecimentos (/loja/...).
"""
from django.urls import path
from apps.establishments.store_views import (
    StoreHomeView,
    StoreMenuView,
    StoreProductDetailView,
    StorePromotionsView,
    StoreInfoView,
    StoreReviewsView,
    AddToCartView,
    CartView,
    CheckoutWhatsAppView,
)

app_name = "store"

urlpatterns = [
    # Página principal da loja
    path("<slug:slug>/", StoreHomeView.as_view(), name="detail"),
    
    # Cardápio
    path("<slug:slug>/cardapio/", StoreMenuView.as_view(), name="menu"),
    path("<slug:slug>/cardapio/<slug:category_slug>/", StoreMenuView.as_view(), name="menu_category"),
    path("<slug:slug>/produto/<slug:product_slug>/", StoreProductDetailView.as_view(), name="product_detail"),
    
    # Promoções
    path("<slug:slug>/promocoes/", StorePromotionsView.as_view(), name="promotions"),
    
    # Informações
    path("<slug:slug>/info/", StoreInfoView.as_view(), name="info"),
    
    # Avaliações (futuro)
    path("<slug:slug>/avaliacoes/", StoreReviewsView.as_view(), name="reviews"),
    
    # Carrinho e WhatsApp
    path("<slug:slug>/carrinho/adicionar/", AddToCartView.as_view(), name="add_to_cart"),
    path("<slug:slug>/carrinho/", CartView.as_view(), name="cart"),
    path("<slug:slug>/checkout/whatsapp/", CheckoutWhatsAppView.as_view(), name="checkout_whatsapp"),
]