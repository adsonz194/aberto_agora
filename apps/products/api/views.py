# apps/products/api/views.py
from rest_framework import viewsets, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q

from apps.products.models import Product, ProductAddon, ProductImage
from apps.products.api.serializers import (
    ProductListSerializer, ProductDetailSerializer,
    ProductCreateSerializer, ProductUpdateSerializer,
    ProductAddonSerializer, ProductImageSerializer,
)
from apps.establishments.permissions import IsEstablishmentStaff
from apps.core.permissions import IsOwnerOrReadOnly


class ProductViewSet(viewsets.ModelViewSet):
    """Produtos do cardápio"""
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_serializer_class(self):
        if self.action == "list":
            return ProductListSerializer
        if self.action in ["create"]:
            return ProductCreateSerializer
        if self.action in ["update", "partial_update"]:
            return ProductUpdateSerializer
        return ProductDetailSerializer
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return Product.objects.filter(establishment=eu.establishment).select_related(
                "category"
            ).prefetch_related("images", "addons", "promotions")
        return Product.objects.none()
    
    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsEstablishmentStaff()]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        if self.action in ["list", "retrieve"]:
            # Filtros públicos
            categoria = self.request.query_params.get("categoria")
            if categoria:
                queryset = queryset.filter(category__slug=categoria)
            
            # Busca
            search = self.request.query_params.get("q")
            if search:
                queryset = queryset.filter(
                    Q(name__icontains=search) |
                    Q(description__icontains=search)
                )
            
            # Filtros
            if self.request.query_params.get("disponivel") == "1":
                queryset = queryset.filter(is_available=True)
            
            if self.request.query_params.get("promocao") == "1":
                queryset = queryset.filter(promotions__isnull=False).distinct()
            
            # Ordenação
            ordenar = self.request.query_params.get("ordenar", "ordem")
            if ordenar == "nome":
                queryset = queryset.order_by("name")
            elif ordenar == "preco_asc":
                queryset = queryset.order_by("price")
            elif ordenar == "preco_desc":
                queryset = queryset.order_by("-price")
            else:
                queryset = queryset.order_by("order", "name")
        
        return queryset
    
    @action(detail=False, methods=["get"], permission_classes=[permissions.AllowAny])
    def destaque(self, request):
        """Produtos em destaque"""
        from apps.establishments.models import Establishment
        est_slug = request.query_params.get("estabelecimento")
        if not est_slug:
            return Response(
                {"error": {"code": "missing_establishment", "message": "Parâmetro estabelecimento obrigatório."}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.get_queryset().filter(
            establishment__slug=est_slug,
            is_featured=True,
            is_available=True,
            is_deleted=False,
            status="active"
        )
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)


class ProductAddonViewSet(viewsets.ModelViewSet):
    """Adicionais/Extras"""
    serializer_class = ProductAddonSerializer
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return ProductAddon.objects.filter(establishment=eu.establishment).prefetch_related("options")
        return ProductAddon.objects.none()
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)


class ProductImageViewSet(viewsets.ModelViewSet):
    """Imagens do produto"""
    serializer_class = ProductImageSerializer
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return ProductImage.objects.filter(product__establishment=eu.establishment)
        return ProductImage.objects.none()
    
    def perform_create(self, serializer):
        product_id = self.kwargs.get("product_pk")
        from apps.products.models import Product
        product = Product.objects.filter(id=product_id, establishment__users__user=self.request.user).first()
        if product:
            serializer.save(product=product)


# ==============================================================================
# CARRINHO & CHECKOUT WHATSAPP (PÚBLICO)
# ==============================================================================

class CartViewSet(viewsets.ViewSet):
    """Carrinho de compras (session-based)"""
    permission_classes = [permissions.AllowAny]
    
    def get_cart(self, request, establishment):
        cart_key = f"cart_{establishment.id}"
        return request.session.get(cart_key, {"items": []})
    
    def save_cart(self, request, establishment, cart):
        cart_key = f"cart_{establishment.id}"
        request.session[cart_key] = cart
        request.session.modified = True
    
    def list(self, request):
        """GET /api/v1/estabelecimentos/{slug}/carrinho/"""
        from apps.establishments.models import Establishment
        slug = self.kwargs.get("establishment_slug")
        establishment = Establishment.objects.filter(slug=slug, is_publicly_visible=True).first()
        
        if not establishment:
            return Response(
                {"error": {"code": "not_found", "message": "Estabelecimento não encontrado."}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        cart = self.get_cart(request, establishment)
        
        # Enriquecer itens
        enriched_items = []
        subtotal = 0
        
        for item in cart["items"]:
            from apps.products.models import Product
            product = Product.objects.filter(id=item["product_id"], is_available=True).first()
            if product:
                item_total = product.current_price * item["quantity"]
                # Adicionais
                addons_total = 0
                for addon_data in item.get("addons", []):
                    from apps.products.models import ProductAddonOption
                    opt = ProductAddonOption.objects.filter(id=addon_data["option_id"]).first()
                    if opt:
                        addons_total += opt.price * addon_data.get("quantity", 1)
                
                item["product"] = {
                    "id": str(product.id),
                    "name": product.name,
                    "price": str(product.current_price),
                    "image": product.images.first().image.url if product.images.first() else None,
                }
                item["addons_total"] = str(addons_total)
                item["total"] = str(item_total + addons_total)
                subtotal += item_total + addons_total
                enriched_items.append(item)
        
        return Response({
            "items": enriched_items,
            "subtotal": str(subtotal),
            "delivery_fee": str(establishment.delivery_fee),
            "total": str(subtotal + establishment.delivery_fee),
            "min_order_value": str(establishment.min_order_value),
            "can_checkout": subtotal >= establishment.min_order_value,
        })
    
    def create(self, request):
        """POST /api/v1/estabelecimentos/{slug}/carrinho/adicionar/"""
        from apps.establishments.models import Establishment
        from apps.products.models import Product, ProductAddonOption
        from decimal import Decimal
        
        slug = self.kwargs.get("establishment_slug")
        establishment = Establishment.objects.filter(slug=slug, is_publicly_visible=True).first()
        
        if not establishment:
            return Response(
                {"error": {"code": "not_found", "message": "Estabelecimento não encontrado."}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        product_id = request.data.get("product_id")
        quantity = int(request.data.get("quantity", 1))
        addons = request.data.get("addons", [])  # [{"option_id": "...", "quantity": 1}]
        notes = request.data.get("notes", "")
        
        product = Product.objects.filter(
            id=product_id, 
            establishment=establishment, 
            is_available=True,
            is_deleted=False,
            status="active"
        ).first()
        
        if not product:
            return Response(
                {"error": {"code": "product_not_found", "message": "Produto não encontrado."}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Validar adicionais
        addons_data = []
        for addon_item in addons:
            opt_id = addon_item.get("option_id")
            addon_qty = int(addon_item.get("quantity", 1))
            opt = ProductAddonOption.objects.filter(id=opt_id, addon__product=product, is_available=True).first()
            if opt:
                addons_data.append({
                    "option_id": str(opt.id),
                    "name": opt.name,
                    "price": str(opt.price),
                    "quantity": addon_qty,
                })
        
        cart = self.get_cart(request, establishment)
        
        # Chave única: produto + adicionais
        addons_key = ",".join(sorted([a["option_id"] for a in addons_data]))
        item_key = f"{product.id}:{addons_key}"
        
        existing = None
        for item in cart["items"]:
            if item.get("key") == item_key:
                existing = item
                break
        
        if existing:
            existing["quantity"] += quantity
        else:
            cart["items"].append({
                "key": item_key,
                "product_id": str(product.id),
                "quantity": quantity,
                "addons": addons_data,
                "notes": notes,
            })
        
        self.save_cart(request, establishment, cart)
        
        return Response({"message": "Adicionado ao carrinho.", "cart_count": len(cart["items"])})
    
    def destroy(self, request, pk=None):
        """DELETE /api/v1/estabelecimentos/{slug}/carrinho/{item_key}/"""
        from apps.establishments.models import Establishment
        slug = self.kwargs.get("establishment_slug")
        establishment = Establishment.objects.filter(slug=slug).first()
        
        if not establishment:
            return Response(status=status.HTTP_404_NOT_FOUND)
        
        cart = self.get_cart(request, establishment)
        cart["items"] = [item for item in cart["items"] if item.get("key") != pk]
        self.save_cart(request, establishment, cart)
        
        return Response({"message": "Item removido."})
    
    @action(detail=False, methods=["post"])
    def clear(self, request):
        """POST /api/v1/estabelecimentos/{slug}/carrinho/limpar/"""
        from apps.establishments.models import Establishment
        slug = self.kwargs.get("establishment_slug")
        establishment = Establishment.objects.filter(slug=slug).first()
        
        if establishment:
            cart_key = f"cart_{establishment.id}"
            if cart_key in request.session:
                del request.session[cart_key]
                request.session.modified = True
        
        return Response({"message": "Carrinho limpo."})


class CheckoutWhatsAppView(views.APIView):
    """POST /api/v1/estabelecimentos/{slug}/checkout/whatsapp/"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request, establishment_slug):
        from apps.establishments.models import Establishment
        from apps.analytics.tasks import track_order_initiated
        from decimal import Decimal
        
        establishment = Establishment.objects.filter(
            slug=establishment_slug, 
            is_publicly_visible=True
        ).first()
        
        if not establishment:
            return Response(
                {"error": {"code": "not_found", "message": "Estabelecimento não encontrado."}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if not establishment.accepting_orders:
            return Response(
                {"error": {"code": "not_accepting_orders", "message": "Não aceitando pedidos no momento."}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        cart_key = f"cart_{establishment.id}"
        cart = request.session.get(cart_key, {"items": []})
        
        if not cart["items"]:
            return Response(
                {"error": {"code": "empty_cart", "message": "Carrinho vazio."}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Calcular totais (SERVER-SIDE)
        enriched_items = []
        subtotal = Decimal("0")
        
        for item in cart["items"]:
            from apps.products.models import Product, ProductAddonOption
            product = Product.objects.filter(id=item["product_id"], is_available=True).first()
            if not product:
                continue
            
            item_total = product.current_price * item["quantity"]
            addons_total = Decimal("0")
            addons_detail = []
            
            for addon_data in item.get("addons", []):
                opt = ProductAddonOption.objects.filter(id=addon_data["option_id"]).first()
                if opt:
                    addon_cost = opt.price * addon_data.get("quantity", 1)
                    addons_total += addon_cost
                    addons_detail.append({
                        "name": opt.name,
                        "price": str(opt.price),
                        "quantity": addon_data.get("quantity", 1),
                    })
            
            total_item = item_total + addons_total
            subtotal += total_item
            
            enriched_items.append({
                "product": {
                    "id": str(product.id),
                    "name": product.name,
                    "price": str(product.current_price),
                },
                "quantity": item["quantity"],
                "addons": addons_detail,
                "notes": item.get("notes", ""),
                "total": str(total_item),
            })
        
        if subtotal < establishment.min_order_value:
            return Response(
                {"error": {"code": "min_order", "message": f"Valor mínimo: R$ {establishment.min_order_value:.2f}"}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Montar mensagem WhatsApp
        lines = [
            f"🛒 *Novo Pedido - {establishment.display_name}*",
            "",
        ]
        
        for i, item in enumerate(enriched_items, 1):
            lines.append(f"{i}. *{item['product']['name']}*")
            lines.append(f"   Qtd: {item['quantity']} x R$ {item['product']['price']} = R$ {Decimal(item['product']['price']) * item['quantity']:.2f}")
            if item["addons"]:
                for addon in item["addons"]:
                    lines.append(f"   + {addon['name']} (R$ {addon['price']}) x {addon['quantity']}")
            if item["notes"]:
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
        lines.append(f"🕐 {timezone.now().strftime('%d/%m/%Y %H:%M')}")
        lines.append("")
        lines.append("⚠️ *Pedido via Aberto Agora*")
        lines.append("O estabelecimento confirmará disponibilidade, valor final e condições.")
        
        message = "\n".join(lines)
        
        # Analytics
        track_order_initiated.delay(str(establishment.id), request.session.session_key, {
            "items_count": len(enriched_items),
            "subtotal": str(subtotal),
            "total": str(total),
        })
        
        # Limpar carrinho
        cart_key = f"cart_{establishment.id}"
        if cart_key in request.session:
            del request.session[cart_key]
            request.session.modified = True
        
        whatsapp_url = establishment.get_whatsapp_url(message)
        
        return Response({
            "whatsapp_url": whatsapp_url,
            "message": "Redirecionando para WhatsApp...",
        })