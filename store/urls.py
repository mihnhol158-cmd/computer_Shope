from django.urls import path
from . import views

app_name = "store"

urlpatterns = [
    path("", views.home, name="home"),                                   # landing page
    path("shop/", views.catalog, name="catalog"),                        # product list
    path("shop/category/<slug:category_slug>/", views.catalog, name="category"),
    path("product/<slug:slug>/", views.product_detail, name="product_detail"),
    path("cart/", views.cart_detail, name="cart_detail"),
    path("cart/add/<int:product_id>/", views.cart_add, name="cart_add"),
    path("cart/update/<int:product_id>/", views.cart_update, name="cart_update"),
    path("cart/remove/<int:product_id>/", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/success/", views.order_success, name="order_success"),
    path("orders/", views.order_list, name="order_list"),                # order page
    path("orders/<int:order_id>/", views.order_detail, name="order_detail"),
    path("accounts/register/", views.register, name="register"),
]
