"""
Views das páginas públicas dos estabelecimentos (Store).
"""
import json
from django.shortcuts import render, get_object_or_404, redirect
from django.views import View
from django.views.generic import DetailView, TemplateView
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from django.db.models import Prefetch, Q

from apps.establishments.models import Establishment, BusinessHours, BusinessHoursException
from apps.products.models import Product, MenuCategory, ProductAddon
from apps.promotions.models import Promotion
from apps.core.exceptions import handle_exceptions


class StoreBaseView(DetailView):
    """Base view para páginas da loja."""
    model = Establishment
    slug_url_kwarg = "slug"
    pk_url_kwarg = None
    
    def get_queryset(self):
        return Establishment.objects.publicly_visible().select_related(
            "address_city", "address_locality", "primary_category"
        ).prefetch_related(
            "categories", "images", "business_hours", "hours_exceptions"
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        establishment = self.object
        
        # Status
        context["is_open_now"] = establishment.is_open_now()
        context["current_status"] = establishment.get_current_status_display()
        context["next_opening"] = establishment.get_next_opening_time()
        
        # Imagens
        context["logo"] = establishment.images.filter(image_type="logo").first()
        context["cover"] = establishment.images.filter(image_type="cover").first()
        
        # WhatsApp
        context["whatsapp_url"] = establishment.get_whatsapp_url()
        
        return context


class StoreHomeView(StoreBaseView):
    """Página inicial da loja (/loja/nome-do-estabelecimento)."""
    template_name = "store/home.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        establishment = self.object
        
        # Promoções em destaque
        context["featured_promotions"] = establishment.promotions.filter(
            is_active=True, is_featured=True, is_deleted=False,
            valid_from__lte=timezone.now(), valid_until__gte=timezone.now()
        )[:3]
        
        # Categorias do cardápio com contagem de produtos
        context["menu_categories"] = establishment.menu_categories.filter(
            is_active=True, is_deleted=False
        ).prefetch_related(
            Prefetch(
                "products",
                queryset=Product.objects.active().filter(
                    is_available=True, is_deleted=False
                ).prefetch_related("images")[:4],  # Preview
            )
        ).order_by("order", "name")
        
        # Horários de hoje
        today_weekday = timezone.localtime(timezone.now()).weekday()
        context["today_hours"] = establishment.business_hours.filter(
            weekday=today_weekday, is_active=True
        ).first()
        
        # Meta
        context["page_title"] = f"{establishment.display_name} - Aberto Agora"
        context["page_description"] = establishment.description or f"Peça agora no {establishment.display_name} pelo WhatsApp!"
        
        return context


class StoreMenuView(StoreBaseView):
    """Cardápio completo da loja."""
    template_name = "store/menu.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        establishment = self.object
        category_slug = self.kwargs.get("category_slug")
        
        # Todas as categorias do cardápio
        menu_categories = establishment.menu_categories.filter(
            is_active=True, is_deleted=False
        ).prefetch_related(
            Prefetch(
                "products",
                queryset=Product.objects.active().filter(
                    is_available=True, is_deleted=False
                ).prefetch_related("images", "addons", "promotions"),
            )
        ).order_by("order", "name")
        
        # Filtrar por categoria se especificada
        active_category = None
        if category_slug:
            active_category = get_object_or_404(
                MenuCategory,
                establishment=establishment,
                slug=category_slug,
                is_active=True,
                is_deleted=False,
            )
            menu_categories = menu_categories.filter(pk=active_category.pk)
        
        context["menu_categories"] = menu_categories
        context["active_category"] = active_category
        context["all_categories"] = establishment.menu_categories.filter(
            is_active=True, is_deleted=False
        ).order_by("order", "name")
        
        # Promoções ativas
        context["promotions"] = establishment.promotions.filter(
            is_active=True, is_deleted=False,
            valid_from__lte=timezone.now(), valid_until__gte=timezone.now()
        ).prefetch_related("products")
        
        context["page_title"] = f"Cardápio - {establishment.display_name}"
        return context


class StoreProductDetailView(StoreBaseView):
    """Detalhes de um produto (modal ou página)."""
    template_name = "store/product_detail.html"
    
    def get(self, request, *args, **kwargs):
        establishment = self.get_object()
        product_slug = kwargs.get("product_slug")
        
        product = get_object_or_404(
            Product.objects.active().filter(
                establishment=establishment,
                is_available=True,
                is_deleted=False,
            ).prefetch_related("images", "addons", "addons__options"),
            slug=product_slug,
        )
        
        context = self.get_context_data(**kwargs)
        context["product"] = product
        context["page_title"] = f"{product.name} - {establishment.display_name}"
        
        # Produtos relacionados (mesma categoria)
        context["related_products"] = Product.objects.active().filter(
            establishment=establishment,
            category=product.category,
            is_available=True,
            is_deleted=False,
        ).exclude(pk=product.pk)[:4]
        
        return render(request, self.template_name, context)


class StorePromotionsView(StoreBaseView):
    """Promoções do estabelecimento."""
    template_name = "store/promotions.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        establishment = self.object
        
        promotions = establishment.promotions.filter(
            is_active=True, is_deleted=False,
            valid_from__lte=timezone.now(), valid_until__gte=timezone.now()
        ).prefetch_related("products", "products__images").order_by("-is_featured", "-created_at")
        
        context["promotions"] = promotions
        context["page_title"] = f"Promoções - {establishment.display_name}"
        return context


class StoreInfoView(StoreBaseView):
    """Informações do estabelecimento."""
    template_name = "store/info.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        establishment = self.object
        
        # Horários da semana
        context["business_hours"] = establishment.business_hours.filter(
            is_active=True
        ).order_by("weekday")
        
        # Exceções próximas
        context["upcoming_exceptions"] = establishment.hours_exceptions.filter(
            date__gte=timezone.now().date(),
        ).order_by("date")[:10]
        
        # Imagens da galeria
        context["gallery"] = establishment.images.filter(
            image_type__in=["gallery", "ambience", "exterior"]
        ).order_by("order")
        
        context["page_title"] = f"Informações - {establishment.display_name}"
        return context


class StoreReviewsView(StoreBaseView):
    """Avaliações (placeholder para futuro)."""
    template_name = "store/reviews.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Avaliações - {self.object.display_name}"
        context["reviews"] []  # Futuro
        return context


# ==============================================================================
# CARRINHO E WHATSAPP CHECKOUT
# ==============================================================================

class CartMixin:
    """Mixin para manipular carrinho na sessão."""
    
    def get_cart(self, request, establishment):
        """Obtém carrinho da sessão."""
        cart_key = f"cart_{establishment.pk}"
        return request.session.get(cart_key, {"items": [], "updated_at": None})
    
    def save_cart(self, request, establishment, cart):
        """Salva carrinho na sessão."""
        cart_key = f"cart_{establishment.pk}"
        cart["updated_at"] = timezone.now().isoformat()
        request.session[cart_key] = cart
        request.session.modified = True
    
    def clear_cart(self, request, establishment):
        """Limpa carrinho."""
        cart_key = f"cart_{establishment.pk}"
        if cart_key in request.session:
            del request.session[cart_key]
            request.session.modified = True


class AddToCartView(CartMixin, View):
    """Adiciona produto ao carrinho (HTMX/AJAX)."""
    
    def post(self, request, slug):
        establishment = get_object_or_404(Establishment.objects.publicly_visible(), slug=slug)
        
        product_id = request.POST.get("product_id")
        quantity = int(request.POST.get("quantity", 1))
        addon_ids = request.POST.getlist("addons")
        notes = request.POST.get("notes", "")
        
        product = get_object_or_404(
            Product.objects.active(),
            pk=product_id,
            establishment=establishment,
            is_available=True,
        )
        
        # Validar adicionais
        selected_addons = []
        addons_price = 0
        if addon_ids:
            addons = ProductAddon.objects.filter(
                pk__in=addon_ids,
                product=product,
                is_active=True,
            ).prefetch_related("options")
            
            for addon in addons:
                # Para simplificar, assumir que addon_ids são IDs de opções
                # Implementação completa requer mais lógica
                pass
        
        # Obter/criar carrinho
        cart = self.get_cart(request, establishment)
        
        # Verificar se item já existe (mesmo produto + mesmos adicionais)
        item_key = f"{product.pk}:{','.join(sorted(addon_ids))}"
        existing_item = None
        for item in cart["items"]:
            if item.get("key") == item_key:
                existing_item = item
                break
        
        if existing_item:
            existing_item["quantity"] += quantity
        else:
            cart["items"].append({
                "key": item_key,
                "product_id": str(product.pk),
                "product_name": product.name,
                "product_slug": product.slug,
                "unit_price": str(product.price),
                "quantity": quantity,
                "addons": addon_ids,
                "notes": notes,
            })
        
        self.save_cart(request, establishment, cart)
        
        # Retornar HTML do carrinho atualizado (para HTMX)
        return render(request, "store/partials/cart_dropdown.html", {
            "cart": cart,
            "establishment": establishment,
        })


class CartView(CartMixin, StoreBaseView):
    """Visualização do carrinho."""
    template_name = "store/cart.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        establishment = self.object
        
        cart = self.get_cart(self.request, establishment)
        
        # Enriquecer itens com dados do produto
        enriched_items = []
        subtotal = 0
        
        for item in cart["items"]:
            product = Product.objects.filter(pk=item["product_id"]).first()
            if product:
                item["product"] = product
                item["total_price"] = product.price * item["quantity"]
                subtotal += item["total_price"]
                enriched_items.append(item)
        
        context["cart_items"] = enriched_items
        context["subtotal"] = subtotal
        context["delivery_fee"] = establishment.delivery_fee
        context["total"] = subtotal + establishment.delivery_fee
        context["min_order_value"] = establishment.min_order_value
        context["can_checkout"] = subtotal >= establishment.min_order_value
        
        context["page_title"] = f"Carrinho - {establishment.display_name}"
        return context


class CheckoutWhatsAppView(CartMixin, View):
    """Finaliza pedido e redireciona para WhatsApp."""
    
    def post(self, request, slug):
        establishment = get_object_or_404(Establishment.objects.publicly_visible(), slug=slug)
        
        cart = self.get_cart(request, establishment)
        
        if not cart["items"]:
            messages.error(request, "Carrinho vazio.")
            return redirect("store:cart", slug=slug)
        
        # Verificar valor mínimo
        subtotal = sum(
            Product.objects.get(pk=item["product_id"]).price * item["quantity"]
            for item in cart["items"]
            if Product.objects.filter(pk=item["product_id"]).exists()
        )
        
        if subtotal < establishment.min_order_value:
            messages.error(request, f"Valor mínimo do pedido: R$ {establishment.min_order_value:.2f}")
            return redirect("store:cart", slug=slug)
        
        # Verificar se está aceitando pedidos
        if not establishment.accepting_orders:
            messages.error(request, "Este estabelecimento não está aceitando pedidos no momento.")
            return redirect("store:cart", slug=slug)
        
        # Gerar mensagem do WhatsApp
        whatsapp_message = self.build_whatsapp_message(establishment, cart, subtotal, request)
        
        # Registrar analytics
        from apps.analytics.tasks import track_order_initiated
        track_order_initiated.delay(str(establishment.pk), request.session.session_key, {
            "items_count": len(cart["items"]),
            "subtotal": str(subtotal),
        })
        
        # Limpar carrinho
        self.clear_cart(request, establishment)
        
        # Redirecionar para WhatsApp
        whatsapp_url = establishment.get_whatsapp_url(message=whatsapp_message)
        return redirect(whatsapp_url)
    
    def build_whatsapp_message(self, establishment, cart, subtotal, request):
        """Constrói mensagem formatada para WhatsApp."""
        lines = [
            f"🛒 *Novo Pedido - {establishment.display_name}*",
            "",
        ]
        
        for i, item in enumerate(cart["items"], 1):
            product = Product.objects.filter(pk=item["product_id"]).first()
            if not product:
                continue
            
            lines.append(f"{i}. *{product.name}*")
            lines.append(f"   Qtd: {item['quantity']} x R$ {product.price:.2f} = R$ {product.price * item['quantity']:.2f}")
            
            if item.get("addons"):
                lines.append(f"   Adicionais: {', '.join(item['addons'])}")
            
            if item.get("notes"):
                lines.append(f"   Obs: {item['notes']}")
            
            lines.append("")
        
        lines.extend([
            "─" * 30,
            f"📦 Subtotal: R$ {subtotal:.2f}",
        ])
        
        if establishment.delivery_fee > 0:
            lines.append(f"🚚 Entrega: R$ {establishment.delivery_fee:.2f}")
        
        total = subtotal + establishment.delivery_fee
        lines.append(f"💰 *Total: R$ {total:.2f}*")
        lines.append("")
        
        # Dados do cliente (se logado)
        if request.user.is_authenticated:
            lines.append(f"👤 Cliente: {request.user.get_full_name()}")
            if request.user.phone:
                lines.append(f"📱 Telefone: {request.user.phone}")
        
        lines.extend([
            "",
            f"🕐 Pedido realizado em: {timezone.localtime().strftime('%d/%m/%Y %H:%M')}",
            "",
            "⚠️ *Este é um pedido via Aberto Agora.*",
            "O estabelecimento confirmará disponibilidade, valor final e condições.",
        ])
        
        return "\n".join(lines)


# Adicionar método get_whatsapp_url ao modelo Establishment (já existe no models.py)
# Mas vou adicionar aqui como referência se não tiver