from django.conf import settings
from .cart import Cart
from .models import Category, Product


def cart(request):
    return {
        "cart_count": len(Cart(request)),
        "nav_categories": Category.objects.all(),
        "nav_usages": [u for u in Product.Usage.choices if u[0] != "general"],
        "store": settings.STORE,
        "promo": settings.STORE_PROMO,
    }
