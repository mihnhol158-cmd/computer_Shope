from decimal import Decimal
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from .models import Category, Order, Product

CHECKOUT = {"full_name": "A B", "email": "a@b.com", "phone": "123",
            "address": "Street 1", "payment_method": "cod"}


class StoreTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name="Gear", slug="gear")
        self.p = Product.objects.create(category=cat, name="Bag", slug="bag",
                                        price=Decimal("25.00"), stock=3)

    def add(self, qty):
        return self.client.post(reverse("store:cart_add", args=[self.p.id]), {"quantity": qty})

    def test_cannot_add_more_than_stock(self):
        self.add(5)
        self.assertEqual(self.client.session.get("cart", {}), {})

    def test_checkout_deducts_stock_and_snapshots_price(self):
        self.add(2)
        self.client.post(reverse("store:checkout"), CHECKOUT)
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 1)
        order = Order.objects.get()
        self.assertEqual(order.items.get().price, Decimal("25.00"))
        self.p.price = Decimal("99.00"); self.p.save()
        self.assertEqual(order.total, Decimal("50.00"))
        self.assertEqual(self.client.session["cart"], {})

    def test_checkout_blocked_if_stock_vanished(self):
        self.add(3)
        Product.objects.filter(pk=self.p.pk).update(stock=1)
        self.client.post(reverse("store:checkout"), CHECKOUT)
        self.assertEqual(Order.objects.count(), 0)

    def test_cancel_restores_stock(self):
        self.add(2)
        self.client.post(reverse("store:checkout"), CHECKOUT)
        order = Order.objects.get()
        order.status = Order.Status.CANCELLED
        order.save()
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 3)

    def test_invalid_transition_rejected(self):
        self.add(1)
        self.client.post(reverse("store:checkout"), CHECKOUT)
        order = Order.objects.get()
        order.status = Order.Status.DELIVERED
        with self.assertRaises(ValidationError):
            order.full_clean()


class PageTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name="Dry Skin", slug="dry-skin")
        self.p = Product.objects.create(category=cat, name="Cream", slug="cream",
                                        price=Decimal("10.00"), stock=5)

    def test_landing_is_root_and_lists_concerns(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "ទំព័រដើម")
        self.assertContains(r, "Dry Skin")
        self.assertContains(r, "Cream")

    def test_core_pages_render(self):
        for url in ["/shop/", "/shop/category/dry-skin/", "/product/cream/",
                    "/cart/", "/accounts/login/", "/accounts/register/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_orders_require_login(self):
        r = self.client.get("/orders/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/accounts/login/", r["Location"])

    def test_register_login_order_history(self):
        self.client.post("/accounts/register/", {
            "username": "sok", "password1": "S3cure-pass-77", "password2": "S3cure-pass-77"})
        self.client.post(reverse("store:cart_add", args=[self.p.id]), {"quantity": 2})
        self.client.post(reverse("store:checkout"), CHECKOUT)
        order = Order.objects.get()
        self.assertEqual(order.user.username, "sok")
        self.assertContains(self.client.get("/orders/"), f"#{order.id}")
        self.assertContains(self.client.get(f"/orders/{order.id}/"), "Cream")

    def test_other_users_order_hidden(self):
        self.client.post(reverse("store:cart_add", args=[self.p.id]), {"quantity": 1})
        self.client.post(reverse("store:checkout"), CHECKOUT)
        order = Order.objects.get()
        from django.test import Client
        self.assertEqual(Client().get(f"/orders/{order.id}/").status_code, 404)


class ComputerStoreTests(TestCase):
    def setUp(self):
        from django.core.management import call_command
        call_command("seed_demo", "--no-images", verbosity=0)

    def test_seed_is_idempotent(self):
        from django.core.management import call_command
        n = Product.objects.count()
        call_command("seed_demo", "--no-images", verbosity=0)
        self.assertEqual(Product.objects.count(), n)

    def test_filter_by_brand_use_and_price(self):
        r = self.client.get("/shop/", {"use": "gaming", "max_price": "900"})
        names = [p.name for p in r.context["products"]]
        self.assertIn("Acer Nitro V 15", names)
        self.assertNotIn("Gaming PC Ryzen 5 / RTX 4060", names)   # $1099 > max
        self.assertNotIn("ASUS Vivobook 15", names)               # not gaming
        r = self.client.get("/shop/", {"brand": "lg"})
        self.assertEqual([p.brand for p in r.context["products"]], ["LG"])

    def test_bad_price_input_is_ignored(self):
        r = self.client.get("/shop/", {"min_price": "abc", "max_price": "nan"})
        self.assertEqual(r.status_code, 200)

    def test_sort_price_ascending(self):
        r = self.client.get("/shop/", {"sort": "price_asc"})
        prices = [p.price for p in r.context["products"]]
        self.assertEqual(prices, sorted(prices))

    def test_sold_out_laptop_visible_but_cannot_be_added(self):
        p = Product.objects.get(slug="hp-pavilion-14")
        self.assertContains(self.client.get(p.get_absolute_url()), "Out of Stock")
        self.client.post(reverse("store:cart_add", args=[p.id]), {"quantity": 1})
        self.assertEqual(self.client.session.get("cart", {}), {})

    def test_detail_shows_specs(self):
        r = self.client.get("/product/acer-nitro-v-15/")
        self.assertContains(r, "RTX 4050")
        self.assertContains(r, "24 ខែ")


class DesignFeatureTests(TestCase):
    def setUp(self):
        from django.core.management import call_command
        call_command("seed_demo", "--no-images", verbosity=0)

    def test_discount_shown(self):
        p = Product.objects.get(slug="acer-nitro-v-15")
        self.assertTrue(p.has_discount)
        self.assertEqual(p.discount_percent, 10)
        self.assertContains(self.client.get(p.get_absolute_url()), "បញ្ចុះតម្លៃ 10%")

    def test_in_stock_filter_hides_sold_out(self):
        names = [p.name for p in self.client.get("/shop/", {"in_stock": "1"}).context["products"]]
        self.assertNotIn("HP Pavilion 14", names)
        names = [p.name for p in self.client.get("/shop/").context["products"]]
        self.assertIn("HP Pavilion 14", names)

    def test_multi_brand_and_gpu_filters(self):
        r = self.client.get("/shop/", {"brand": ["ASUS", "LG"]})
        self.assertEqual(sorted({p.brand for p in r.context["products"]}), ["ASUS", "LG"])
        r = self.client.get("/shop/", {"gpu": "RTX 4050 6GB"})
        self.assertEqual([p.name for p in r.context["products"]], ["Acer Nitro V 15"])

    def test_header_search_with_category(self):
        r = self.client.get("/shop/", {"cat": "monitors", "q": "LG"})
        self.assertEqual([p.brand for p in r.context["products"]], ["LG"])

    def test_cart_add_blocks_open_redirect(self):
        p = Product.objects.get(slug="asus-vivobook-15")
        r = self.client.post(reverse("store:cart_add", args=[p.id]),
                             {"quantity": 1, "next": "https://evil.example/"})
        self.assertEqual(r["Location"], reverse("store:cart_detail"))
        r = self.client.post(reverse("store:cart_add", args=[p.id]),
                             {"quantity": 1, "next": "/shop/"})
        self.assertEqual(r["Location"], "/shop/")

    def test_pagination(self):
        from decimal import Decimal
        cat = Category.objects.first()
        for i in range(15):
            Product.objects.create(category=cat, name=f"X{i}", slug=f"x{i}", price=Decimal("1"), stock=1)
        r = self.client.get("/shop/")
        self.assertTrue(r.context["products"].has_next())
        self.assertEqual(self.client.get("/shop/?page=2").status_code, 200)

    def test_all_pages_render(self):
        for url in ["/", "/shop/", "/shop/category/laptops/", "/product/acer-nitro-v-15/",
                    "/cart/", "/accounts/login/", "/accounts/register/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)


class ProductPageAndImagesTests(TestCase):
    def setUp(self):
        from django.core.management import call_command
        call_command("seed_demo", "--no-images", verbosity=0)
        self.p = Product.objects.get(slug="acer-nitro-v-15")

    def test_detail_has_key_specs_gifts_savings_and_no_fake_reviews(self):
        r = self.client.get(self.p.get_absolute_url())
        self.assertContains(r, "RTX 4050")
        self.assertContains(r, "Mouse Gaming")          # gift
        self.assertContains(r, "ចំណេញបាន $100")          # savings
        self.assertNotContains(r, "មតិយោបល់")            # no invented reviews

    def test_buy_now_goes_to_checkout(self):
        r = self.client.post(reverse("store:cart_add", args=[self.p.id]),
                             {"quantity": 1, "buy_now": "1"})
        self.assertEqual(r["Location"], reverse("store:checkout"))
        self.assertEqual(self.client.session["cart"], {str(self.p.id): 1})

    def test_buy_now_not_followed_when_stock_too_low(self):
        r = self.client.post(reverse("store:cart_add", args=[self.p.id]),
                             {"quantity": 99, "buy_now": "1"})
        self.assertNotEqual(r["Location"], reverse("store:checkout"))

    def test_gallery_and_seeded_pictures(self):
        import shutil, tempfile
        from django.core.management import call_command
        from django.test import override_settings
        tmp = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=tmp):
                call_command("seed_demo", verbosity=0)
                p = Product.objects.get(slug="acer-nitro-v-15")
                self.assertTrue(p.image)
                self.assertEqual(p.images.count(), 2)
                self.assertEqual(len(p.gallery), 3)
                total = Product.objects.count()
                self.assertEqual(Product.objects.filter(image="").count(), 0)
                call_command("seed_demo", verbosity=0)            # idempotent
                self.assertEqual(Product.objects.get(pk=p.pk).images.count(), 2)
                self.assertEqual(Product.objects.count(), total)
                r = self.client.get(p.get_absolute_url())
                self.assertContains(r, 'data-src="/media/products/gallery/')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
