"""
Views públicas para o marketplace.
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView, DetailView, TemplateView
from django.db.models import Q, Count, Prefetch
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.utils import timezone
from django.contrib import messages
from django.urls import reverse

from apps.establishments.models import (
    Establishment, City, Locality, EstablishmentCategory,
    BusinessHours, BusinessHoursException,
)
from apps.categories.models import Category
from apps.products.models import Product, MenuCategory
from apps.promotions.models import Promotion
from apps.advertising.models import AdCampaign, AdBanner
from apps.core.exceptions import handle_exceptions


# ==============================================================================
# HOMEPAGE / MARKETPLACE
# ==============================================================================

class HomePageView(TemplateView):
    """Página inicial do marketplace."""
    template_name = "public/home.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Cidades ativas
        context["cities"] = City.objects.filter(
            is_active=True, is_deleted=False
        ).order_by("-is_main_city", "display_order", "name")[:10]
        
        # Categorias principais
        context["establishment_categories"] = EstablishmentCategory.objects.filter(
            is_active=True
        ).order_by("display_order", "name")
        
        # Estabelecimentos abertos agora (limitado)
        open_now = Establishment.objects.publicly_visible().filter(
            temporarily_closed=False,
        ).select_related(
            "address_city", "primary_category"
        ).prefetch_related(
            "categories", "images"
        )[:8]
        
        # Filtrar os que estão abertos agora
        context["open_now"] = [est for est in open_now if est.is_open_now()][:6]
        
        # Estabelecimentos em destaque
        context["featured"] = Establishment.objects.featured()[:6]
        
        # Estabelecimentos patrocinados
        context["sponsored"] = Establishment.objects.sponsored()[:4]
        
        # Promoções ativas
        context["promotions"] = Promotion.objects.active().filter(
            establishment__is_publicly_visible=True,
        ).select_related("establishment", "establishment__address_city")[:6]
        
        # Banners da homepage
        context["banners"] = AdBanner.objects.active().filter(
            placement="homepage",
        ).order_by("order")[:5]
        
        # Categorias de cardápio populares (para navegação rápida)
        context["popular_menu_categories"] = Category.objects.filter(
            is_active=True,
            parent__isnull=True,
        ).annotate(
            establishments_count=Count(
                "establishments",
                filter=Q(establishments__is_publicly_visible=True)
            )
        ).filter(establishments_count__gt=0).order_by("-establishments_count")[:8]
        
        context["page_title"] = "Aberto Agora - Encontre o que está aberto agora"
        context["page_description"] = "Marketplace regional de Mata de São João e cidades próximas. Restaurantes, lanchonetes, pizzarias, mercados e mais."
        
        return context


class EstablishmentListView(ListView):
    """Lista de estabelecimentos com filtros."""
    model = Establishment
    template_name = "public/establishment_list.html"
    context_object_name = "establishments"
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Establishment.objects.publicly_visible().select_related(
            "address_city", "primary_category"
        ).prefetch_related(
            "categories", "images", "promotions"
        )
        
        # Filtros
        # Cidade
        city_slug = self.request.GET.get("cidade")
        if city_slug:
            queryset = queryset.filter(address_city__slug=city_slug)
        
        # Localidade
        locality_slug = self.request.GET.get("localidade")
        if locality_slug:
            queryset = queryset.filter(address_locality__slug=locality_slug)
        
        # Categoria
        category_slug = self.request.GET.get("categoria")
        if category_slug:
            queryset = queryset.filter(categories__slug=category_slug)
        
        # Aberto agora
        if self.request.GET.get("aberto") == "1":
            # Filtrar em Python (otimizar depois com cache)
            open_ids = []
            for est in queryset:
                if est.is_open_now():
                    open_ids.append(est.pk)
            queryset = queryset.filter(pk__in=open_ids)
        
        # Promoções
        if self.request.GET.get("promocao") == "1":
            queryset = queryset.filter(promotions__isnull=False).distinct()
        
        # Destaque/Patrocinado
        if self.request.GET.get("destaque") == "1":
            queryset = queryset.filter(is_featured=True)
        if self.request.GET.get("patrocinado") == "1":
            queryset = queryset.filter(is_sponsored=True)
        
        # Busca textual
        search = self.request.GET.get("q")
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(trade_name__icontains=search) |
                Q(description__icontains=search) |
                Q(address_street__icontains=search) |
                Q(address_neighborhood__icontains=search) |
                Q(categories__name__icontains=search)
            ).distinct()
        
        # Ordenação
        sort = self.request.GET.get("ordenar", "relevancia")
        if sort == "nome":
            queryset = queryset.order_by("name")
        elif sort == "avaliacao":
            queryset = queryset.order_by("-rating", "-reviews_count")
        elif sort == "aberto":
            # Colocar abertos primeiro (requer processamento em Python)
            pass
        else:
            # Relevância: patrocinados > destaque > abertos > recentes
            queryset = queryset.order_by(
                "-is_sponsored", "-is_featured", "-created_at"
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Filtros para o template
        context["cities"] = City.objects.filter(is_active=True, is_deleted=False).order_by("name")
        context["categories"] = EstablishmentCategory.objects.filter(is_active=True).order_by("display_order", "name")
        
        # Filtros atuais
        context["current_filters"] = {
            "cidade": self.request.GET.get("cidade", ""),
            "localidade": self.request.GET.get("localidade", ""),
            "categoria": self.request.GET.get("categoria", ""),
            "aberto": self.request.GET.get("aberto", ""),
            "promocao": self.request.GET.get("promocao", ""),
            "destaque": self.request.GET.get("destaque", ""),
            "patrocinado": self.request.GET.get("patrocinado", ""),
            "q": self.request.GET.get("q", ""),
            "ordenar": self.request.GET.get("ordenar", "relevancia"),
        }
        
        context["page_title"] = "Estabelecimentos - Aberto Agora"
        return context


class EstablishmentDetailView(DetailView):
    """Página pública do estabelecimento (/loja/nome-do-estabelecimento)."""
    model = Establishment
    template_name = "public/establishment_detail.html"
    context_object_name = "establishment"
    slug_url_kwarg = "slug"
    pk_url_kwarg = None
    
    def get_queryset(self):
        return Establishment.objects.publicly_visible().select_related(
            "address_city", "address_locality", "primary_category", "owner"
        ).prefetch_related(
            "categories",
            "images",
            "business_hours",
            "hours_exceptions",
            "menu_categories__products__images",
            "menu_categories__products__addons",
            "promotions",
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        establishment = self.object
        
        # Incrementar visualizações (async via middleware/analytics)
        # establishment.increment_views()
        
        # Cardápio organizado por categorias
        menu_categories = establishment.menu_categories.filter(
            is_active=True, is_deleted=False
        ).prefetch_related(
            Prefetch(
                "products",
                queryset=Product.objects.active().filter(
                    is_available=True,
                    is_deleted=False,
                ).prefetch_related("images", "addons"),
            )
        ).order_by("order", "name")
        
        context["menu_categories"] = menu_categories
        
        # Promoções ativas
        context["promotions"] = establishment.promotions.filter(
            is_active=True,
            is_deleted=False,
            valid_from__lte=timezone.now(),
            valid_until__gte=timezone.now(),
        ).order_by("-is_featured", "-created_at")
        
        # Horários da semana
        context["business_hours"] = establishment.business_hours.filter(
            is_active=True
        ).order_by("weekday")
        
        # Exceções próximas (próximos 30 dias)
        context["upcoming_exceptions"] = establishment.hours_exceptions.filter(
            date__gte=timezone.now().date(),
            date__lte=timezone.now().date() + timezone.timedelta(days=30),
        ).order_by("date")
        
        # Status atual
        context["is_open_now"] = establishment.is_open_now()
        context["current_status"] = establishment.get_current_status_display()
        context["next_opening"] = establishment.get_next_opening_time()
        
        # Imagens
        context["logo"] = establishment.images.filter(image_type="logo").first()
        context["cover"] = establishment.images.filter(image_type="cover").first()
        context["gallery"] = establishment.images.filter(image_type="gallery").order_by("order")
        
        # WhatsApp link
        context["whatsapp_url"] = establishment.get_whatsapp_url()
        
        # Meta tags
        context["page_title"] = f"{establishment.display_name} - Aberto Agora"
        context["page_description"] = establishment.description or f"Cardápio e informações de {establishment.display_name}. Peça pelo WhatsApp!"
        
        return context


# ==============================================================================
# BUSCA E AUTOCOMPLETE
# ==============================================================================

class SearchView(View):
    """Busca unificada (estabelecimentos, produtos, categorias)."""
    
    def get(self, request):
        query = request.GET.get("q", "").strip()
        
        if not query or len(query) < 2:
            return JsonResponse({"results": []})
        
        results = {
            "establishments": [],
            "products": [],
            "categories": [],
        }
        
        # Buscar estabelecimentos
        establishments = Establishment.objects.publicly_visible().filter(
            Q(name__icontains=query) |
            Q(trade_name__icontains=query) |
            Q(description__icontains=query) |
            Q(categories__name__icontains=query)
        ).distinct().select_related("address_city", "primary_category")[:5]
        
        for est in establishments:
            results["establishments"].append({
                "id": str(est.pk),
                "name": est.display_name,
                "slug": est.slug,
                "category": est.primary_category.name if est.primary_category else "",
                "city": est.address_city.name,
                "is_open": est.is_open_now(),
                "url": reverse("store:detail", kwargs={"slug": est.slug}),
            })
        
        # Buscar produtos
        from apps.products.models import Product
        products = Product.objects.active().filter(
            Q(name__icontains=query) |
            Q(description__icontains=query),
            is_available=True,
            establishment__is_publicly_visible=True,
        ).select_related("establishment", "category")[:5]
        
        for prod in products:
            results["products"].append({
                "id": str(prod.pk),
                "name": prod.name,
                "price": str(prod.price),
                "establishment": prod.establishment.display_name,
                "establishment_slug": prod.establishment.slug,
                "url": reverse("store:detail", kwargs={"slug": prod.establishment.slug}) + f"#produto-{prod.slug}",
            })
        
        # Buscar categorias
        categories = EstablishmentCategory.objects.filter(
            Q(name__icontains=query) | Q(description__icontains=query),
            is_active=True,
        )[:5]
        
        for cat in categories:
            results["categories"].append({
                "id": str(cat.pk),
                "name": cat.name,
                "slug": cat.slug,
                "icon": cat.icon,
                "url": reverse("category_public:detail", kwargs={"slug": cat.slug}),
            })
        
        return JsonResponse({"results": results})


class AutocompleteView(View):
    """Autocomplete para busca."""
    
    def get(self, request):
        query = request.GET.get("q", "").strip()
        limit = min(int(request.GET.get("limit", 8)), 20)
        
        if len(query) < 2:
            return JsonResponse({"suggestions": []})
        
        suggestions = []
        
        # Estabelecimentos
        establishments = Establishment.objects.publicly_visible().filter(
            Q(name__icontains=query) | Q(trade_name__icontains=query)
        ).values("name", "trade_name", "slug")[:limit]
        
        for est in establishments:
            suggestions.append({
                "type": "establishment",
                "text": est["trade_name"] or est["name"],
                "url": reverse("store:detail", kwargs={"slug": est["slug"]}),
            })
        
        # Categorias
        categories = EstablishmentCategory.objects.filter(
            name__icontains=query, is_active=True
        ).values("name", "slug")[:limit]
        
        for cat in categories:
            suggestions.append({
                "type": "category",
                "text": cat["name"],
                "url": reverse("category_public:detail", kwargs={"slug": cat["slug"]}),
            })
        
        return JsonResponse({"suggestions": suggestions[:limit]})


# ==============================================================================
# CATEGORIAS PÚBLICAS
# ==============================================================================

class CategoryListView(ListView):
    """Lista de categorias de estabelecimentos."""
    model = EstablishmentCategory
    template_name = "public/category_list.html"
    context_object_name = "categories"
    
    def get_queryset(self):
        return EstablishmentCategory.objects.filter(is_active=True).order_by("display_order", "name")
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Categorias - Aberto Agora"
        return context


class CategoryDetailView(DetailView):
    """Detalhes da categoria com estabelecimentos."""
    model = EstablishmentCategory
    template_name = "public/category_detail.html"
    context_object_name = "category"
    slug_url_kwarg = "slug"
    
    def get_queryset(self):
        return EstablishmentCategory.objects.filter(is_active=True)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category = self.object
        
        # Estabelecimentos desta categoria
        establishments = Establishment.objects.publicly_visible().filter(
            categories=category
        ).select_related("address_city", "primary_category").prefetch_related("images")
        
        # Paginação
        paginator = Paginator(establishments, 12)
        page = self.request.GET.get("page")
        context["establishments"] = paginator.get_page(page)
        
        context["page_title"] = f"{category.name} - Aberto Agora"
        return context


# ==============================================================================
# PROMOÇÕES PÚBLICAS
# ==============================================================================

class PromotionsListView(ListView):
    """Lista de promoções ativas."""
    model = Promotion
    template_name = "public/promotions_list.html"
    context_object_name = "promotions"
    paginate_by = 12
    
    def get_queryset(self):
        return Promotion.objects.active().filter(
            establishment__is_publicly_visible=True,
        ).select_related(
            "establishment", "establishment__address_city"
        ).prefetch_related("products")
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Promoções - Aberto Agora"
        return context


# ==============================================================================
# WHATSAPP REDIRECT
# ==============================================================================

@handle_exceptions
def whatsapp_redirect(request, establishment_slug):
    """Redireciona para WhatsApp do estabelecimento."""
    establishment = get_object_or_404(
        Establishment.objects.publicly_visible(),
        slug=establishment_slug,
    )
    
    # Registrar clique (async)
    from apps.analytics.tasks import track_whatsapp_click
    track_whatsapp_click.delay(str(establishment.pk), request.session.session_key)
    
    whatsapp_url = establishment.get_whatsapp_url()
    return redirect(whatsapp_url)