from decimal import Decimal
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from store.demo_images import make_image
from store.models import Category, Product, ProductImage

CATEGORIES = {  # name -> Material Symbols icon
    "Laptops": "laptop_mac", "Desktops": "desktop_windows", "Monitors": "monitor",
    "PC Components": "memory", "Accessories": "keyboard",
}
KINDS = {"laptops": "laptop", "desktops": "desktop", "monitors": "monitor",
         "pc-components": "component", "accessories": "accessory"}
GIFTS = {
    "acer-nitro-v-15": "កាតាបកុំព្យូទ័រ\nMouse Gaming\nMousepad Gaming XL",
    "gaming-pc-ryzen-5-rtx-4060": "Keyboard + Mouse Gaming\nសេវាដំឡើង Windows ឥតគិតថ្លៃ",
}
OLD_PRICES = {  # slug -> previous price (shown struck through)
    "acer-nitro-v-15": "999.00", "macbook-air-13-m2": "1099.00", "asus-vivobook-15": "599.00",
    "gaming-pc-ryzen-5-rtx-4060": "1199.00", "samsung-27-odyssey-g5-qhd": "329.00",
}

# category, brand, name, usage, cpu, ram, storage, gpu, display, price, stock, warranty
PRODUCTS = [
    ("Laptops", "ASUS", "ASUS Vivobook 15", "student", "Intel Core i5-1235U", "8GB DDR4", "512GB SSD", "Intel Iris Xe", '15.6" FHD', "549.00", 12, 24),
    ("Laptops", "Lenovo", "Lenovo IdeaPad Slim 5", "office", "AMD Ryzen 5 7530U", "16GB DDR4", "512GB SSD", "AMD Radeon", '14" WUXGA', "649.00", 8, 24),
    ("Laptops", "Acer", "Acer Nitro V 15", "gaming", "Intel Core i5-13420H", "16GB DDR5", "512GB SSD", "RTX 4050 6GB", '15.6" FHD 144Hz', "899.00", 5, 24),
    ("Laptops", "Apple", "MacBook Air 13 M2", "creative", "Apple M2", "8GB", "256GB SSD", "Apple 8-core GPU", '13.6" Retina', "999.00", 3, 12),
    ("Laptops", "HP", "HP Pavilion 14", "student", "Intel Core i3-1315U", "8GB DDR4", "256GB SSD", "Intel UHD", '14" FHD', "429.00", 0, 12),
    ("Desktops", "Dell", "Dell OptiPlex 3000 SFF", "office", "Intel Core i5-12500", "16GB DDR4", "512GB SSD", "Intel UHD 770", "", "699.00", 6, 36),
    ("Desktops", "Custom", "Gaming PC Ryzen 5 / RTX 4060", "gaming", "AMD Ryzen 5 7600", "16GB DDR5", "1TB NVMe SSD", "RTX 4060 8GB", "", "1099.00", 4, 24),
    ("Monitors", "LG", 'LG 24" IPS Monitor 24MR400', "office", "", "", "", "", '23.8" FHD IPS 100Hz', "119.00", 20, 24),
    ("Monitors", "Samsung", 'Samsung 27" Odyssey G5 QHD', "gaming", "", "", "", "", '27" QHD 165Hz', "279.00", 7, 24),
    ("PC Components", "Kingston", "Kingston Fury 16GB DDR5 5600", "general", "", "16GB DDR5", "", "", "", "59.00", 30, 36),
    ("PC Components", "Samsung", "Samsung 980 NVMe SSD 1TB", "general", "", "", "1TB NVMe", "", "", "79.00", 25, 60),
    ("Accessories", "Logitech", "Logitech MX Keys Keyboard", "office", "", "", "", "", "", "99.00", 15, 12),
    ("Accessories", "Logitech", "Logitech M331 Silent Mouse", "general", "", "", "", "", "", "19.00", 40, 12),
]


class Command(BaseCommand):
    help = "Load demo computer-store categories and products (safe to run repeatedly)."

    def add_arguments(self, parser):
        parser.add_argument("--no-images", action="store_true",
                            help="Skip generating illustrated demo pictures")

    def handle(self, *args, **opts):
        cats = {n: Category.objects.update_or_create(
                    slug=slugify(n), defaults={"name": n, "icon": icon})[0]
                for n, icon in CATEGORIES.items()}
        for (cat, brand, name, usage, cpu, ram, storage, gpu, display, price, stock, warranty) in PRODUCTS:
            product, _ = Product.objects.update_or_create(
                slug=slugify(name),
                defaults=dict(category=cats[cat], name=name, brand=brand, usage=usage, cpu=cpu,
                              ram=ram, storage=storage, gpu=gpu, display=display,
                              gifts=GIFTS.get(slugify(name), ""), price=Decimal(price), stock=stock,
                              old_price=Decimal(OLD_PRICES[slugify(name)]) if slugify(name) in OLD_PRICES else None, warranty_months=warranty,
                              description=f"{name} by {brand}. Genuine product with official warranty."))
            if not opts["no_images"]:
                self.make_pictures(product)
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(CATEGORIES)} categories and {len(PRODUCTS)} products."))

    def make_pictures(self, product):
        """Main picture + 2 gallery pictures (close-up, spec card). Only if missing."""
        kind = KINDS.get(product.category.slug, "laptop")
        specs = [(k, v) for k, v in product.specs if k not in ("Best for",)]
        if not product.image:
            product.image.save(f"{product.slug}.png",
                               ContentFile(make_image(kind, product.brand, product.name, specs, 0)))
        if not product.images.exists():
            for pos, variant in enumerate((1, 2)):
                img = ProductImage(product=product, alt=f"{product.name} {pos + 2}", position=pos)
                img.image.save(f"{product.slug}-{variant}.png",
                               ContentFile(make_image(kind, product.brand, product.name, specs, variant)), save=True)
