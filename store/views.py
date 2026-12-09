import math
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Max, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import CheckoutForm, StyledRegisterForm
from .models import Category, Order, OrderItem, Product

PAGE_SIZE = 12


def home(request):
    """Landing page: the first thing visitors see."""
    featured = (Product.objects.filter(is_active=True, stock__gt=0)
                .select_related("category")[:8])
    return render(request, "store/home.html", {"featured": featured})


def catalog(request, category_slug=None):
    # Out-of-stock products stay visible (SEO / awareness) unless "in stock only" is ticked.
    products = Product.objects.filter(is_active=True).select_related("category")
    g = request.GET

    category = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
    elif g.get("cat"):
        category = Category.objects.filter(slug=g["cat"]).first()
    if category:
        products = products.filter(category=category)

    q = g.get("q", "").strip()
    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(brand__icontains=q) | Q(cpu__icontains=q)
            | Q(gpu__icontains=q) | Q(description__icontains=q))

    brands_sel = [b for b in g.getlist("brand") if b]
    if brands_sel:
        bq = Q()
        for b in brands_sel:
            bq |= Q(brand__iexact=b)
        products = products.filter(bq)

    gpus_sel = [x for x in g.getlist("gpu") if x]
    if gpus_sel:
        products = products.filter(gpu__in=gpus_sel)

    use = g.get("use", "")
    if use in dict(Product.Usage.choices):
        products = products.filter(usage=use)
    else:
        use = ""

    in_stock = g.get("in_stock") == "1"
    if in_stock:
        products = products.filter(stock__gt=0)

    for key, lookup in (("min_price", "price__gte"), ("max_price", "price__lte")):
        try:
            val = Decimal(g.get(key, ""))
            if val.is_finite():
                products = products.filter(**{lookup: val})
        except InvalidOperation:
            pass

    sort = g.get("sort", "")
    order = {"price_asc": "price", "price_desc": "-price", "newest": "-created_at"}.get(sort)
    if order:
        products = products.order_by(order)

    # Sidebar facets (built from all active products)
    base = Product.objects.filter(is_active=True)
    sel_lower = {b.lower() for b in brands_sel}
    brand_facets = [
        {"name": r["brand"], "n": r["n"], "checked": r["brand"].lower() in sel_lower}
        for r in base.exclude(brand="").values("brand").annotate(n=Count("id")).order_by("brand")
    ]
    gpu_facets = [
        {"name": x, "checked": x in gpus_sel}
        for x in base.exclude(gpu="").values_list("gpu", flat=True).distinct().order_by("gpu")[:10]
    ]
    top = base.aggregate(m=Max("price"))["m"] or Decimal("50")
    ceiling = max(50, int(math.ceil(float(top) / 50.0) * 50))
    try:
        max_value = min(ceiling, max(0, int(Decimal(g.get("max_price", ceiling)))))
    except (InvalidOperation, ValueError):
        max_value = ceiling

    paginator = Paginator(products, PAGE_SIZE)
    page = paginator.get_page(g.get("page"))
    qs = g.copy()
    qs.pop("page", None)

    return render(request, "store/catalog.html", {
        "products": page, "total": paginator.count, "page_query": qs.urlencode(),
        "category": category, "cat_param": category.slug if (category and not category_slug) else "",
        "q": q, "use": use, "usages": Product.Usage.choices, "sort": sort,
        "in_stock": in_stock, "brand_facets": brand_facets, "gpu_facets": gpu_facets,
        "price_ceiling": ceiling, "max_value": max_value, "min_price": g.get("min_price", ""),
    })


def product_detail(request, slug):
    product = get_object_or_404(Product.objects.prefetch_related("images"), slug=slug, is_active=True)
    related = (Product.objects.filter(is_active=True, category=product.category)
               .exclude(pk=product.pk)[:4])
    return render(request, "store/product_detail.html", {"product": product, "related": related})


def _parse_qty(request):
    try:
        return int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        return 0


def _safe_next(request, default):
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()},
                                               require_https=request.is_secure()):
        return nxt
    return default


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    cart = Cart(request)
    qty = _parse_qty(request)
    new_total = cart.quantity_of(product.id) + qty
    added = False
    if qty < 1:
        messages.error(request, "ចំនួនមិនត្រឹមត្រូវ។")
    elif not product.in_stock:
        messages.error(request, f"{product.name} អស់ស្តុកហើយ។")
    elif new_total > product.stock:
        messages.error(request, f"{product.name} នៅសល់តែ {product.stock} គ្រឿងប៉ុណ្ណោះ។")
    else:
        cart.set(product, new_total)
        added = True
        messages.success(request, f"បានបញ្ចូល {qty} × {product.name} ទៅក្នុងកន្ត្រក។")
    if added and request.POST.get("buy_now"):
        return redirect("store:checkout")
    return redirect(_safe_next(request, "store:cart_detail"))


@require_POST
def cart_update(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    qty = _parse_qty(request)
    if qty < 1:
        Cart(request).remove(product.id)
    elif qty > product.stock:
        messages.error(request, f"{product.name} នៅសល់តែ {product.stock} គ្រឿងប៉ុណ្ណោះ។")
    else:
        Cart(request).set(product, qty)
    return redirect("store:cart_detail")


@require_POST
def cart_remove(request, product_id):
    Cart(request).remove(product_id)
    return redirect("store:cart_detail")


def cart_detail(request):
    cart = Cart(request)
    return render(request, "store/cart.html", {"cart": cart, "items": list(cart)})


def checkout(request):
    cart = Cart(request)
    if len(cart) == 0:
        messages.info(request, "កន្ត្រករបស់អ្នកទទេ។")
        return redirect("store:catalog")

    items = list(cart)
    form = CheckoutForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                # Lock rows so two buyers can't take the last unit at once.
                ids = [i["product"].id for i in items]
                locked = {p.id: p for p in
                          Product.objects.select_for_update().filter(id__in=ids, is_active=True)}
                # Backend gatekeeper: re-verify stock for every line.
                for i in items:
                    p = locked.get(i["product"].id)
                    if p is None or i["quantity"] > p.stock:
                        raise ValueError(f"ស្តុក {i['product'].name} មិនគ្រប់គ្រាន់ទេ។")

                order = form.save(commit=False)
                if request.user.is_authenticated:
                    order.user = request.user
                order.save()
                for i in items:
                    p = locked[i["product"].id]
                    OrderItem.objects.create(
                        order=order, product=p,
                        price=p.price,            # price snapshot
                        quantity=i["quantity"],
                    )
                    Product.objects.filter(pk=p.pk).update(stock=F("stock") - i["quantity"])
        except ValueError as exc:
            messages.error(request, str(exc))
            return redirect("store:cart_detail")

        cart.clear()
        request.session["last_order_id"] = order.id
        return redirect("store:order_success")

    return render(request, "store/checkout.html", {
        "form": form, "items": items, "total": cart.total,
    })


def order_success(request):
    order = get_object_or_404(Order, id=request.session.get("last_order_id"))
    return render(request, "store/order_success.html", {"order": order})


STEPS = ["pending", "paid", "shipped", "delivered"]


@login_required
def order_list(request):
    orders = (Order.objects.filter(user=request.user)
              .prefetch_related("items__product"))
    return render(request, "store/order_list.html", {"orders": orders})


def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    owner = request.user.is_authenticated and order.user_id == request.user.id
    just_placed = request.session.get("last_order_id") == order.id
    if not (owner or just_placed):
        raise Http404
    steps = []
    if order.status != Order.Status.CANCELLED:
        reached = STEPS.index(order.status)
        labels = dict(Order.Status.choices)
        steps = [{"label": labels[s].split(" (")[0], "done": i <= reached}
                 for i, s in enumerate(STEPS)]
    return render(request, "store/order_detail.html", {"order": order, "steps": steps})


def register(request):
    form = StyledRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)          # session cart is kept
        return redirect("store:home")
    return render(request, "registration/register.html", {"form": form})
