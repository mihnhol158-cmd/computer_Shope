from decimal import Decimal
from .models import Product

CART_SESSION_ID = "cart"


class Cart:
    """Session-backed cart: {str(product_id): quantity}."""

    def __init__(self, request):
        self.session = request.session
        self.cart = self.session.setdefault(CART_SESSION_ID, {})

    def _save(self):
        self.session.modified = True

    def quantity_of(self, product_id):
        return self.cart.get(str(product_id), 0)

    def set(self, product, quantity):
        self.cart[str(product.id)] = quantity
        self._save()

    def remove(self, product_id):
        self.cart.pop(str(product_id), None)
        self._save()

    def clear(self):
        self.session[CART_SESSION_ID] = {}
        self._save()

    def __iter__(self):
        products = Product.objects.filter(id__in=self.cart.keys(), is_active=True)
        for product in products:
            qty = self.cart[str(product.id)]
            yield {
                "product": product,
                "quantity": qty,
                "price": product.price,
                "total_price": product.price * qty,
            }

    def __len__(self):
        return sum(self.cart.values())

    @property
    def total(self):
        return sum((i["total_price"] for i in self), Decimal("0"))
