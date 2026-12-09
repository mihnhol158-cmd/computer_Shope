from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import F
from django.urls import reverse


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    icon = models.CharField(
        max_length=40, blank=True,
        help_text="Material Symbols icon name, e.g. laptop_mac, desktop_windows, memory, keyboard")

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    class Usage(models.TextChoices):
        GAMING = "gaming", "Gaming"
        OFFICE = "office", "Office & Business"
        STUDENT = "student", "Student"
        CREATIVE = "creative", "Design & Creative"
        GENERAL = "general", "General"

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    brand = models.CharField(max_length=60, blank=True)
    usage = models.CharField(max_length=10, choices=Usage.choices, default=Usage.GENERAL)
    cpu = models.CharField("CPU / Processor", max_length=100, blank=True)
    ram = models.CharField("RAM", max_length=50, blank=True)
    storage = models.CharField(max_length=100, blank=True)
    gpu = models.CharField("Graphics (GPU)", max_length=100, blank=True)
    display = models.CharField(max_length=100, blank=True)
    model_number = models.CharField(max_length=60, blank=True)
    warranty_months = models.PositiveSmallIntegerField(default=12)
    gifts = models.TextField(blank=True, help_text="Free gifts, one per line (optional)")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    old_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Optional previous price, shown struck through when higher than the price")
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="products/", blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def in_stock(self):
        return self.stock > 0

    @property
    def has_discount(self):
        return bool(self.old_price and self.old_price > self.price)

    @property
    def discount_percent(self):
        return round((1 - self.price / self.old_price) * 100) if self.has_discount else 0

    @property
    def savings(self):
        return self.old_price - self.price if self.has_discount else 0

    @property
    def gift_list(self):
        return [g.strip() for g in self.gifts.splitlines() if g.strip()]

    @property
    def gallery(self):
        """Main image first, then the extra gallery images."""
        urls = [self.image.url] if self.image else []
        return urls + [i.image.url for i in self.images.all()]

    @property
    def key_specs(self):
        rows = [("memory", "CPU", self.cpu), ("videogame_asset", "Graphic Card", self.gpu),
                ("tv", "អេក្រង់ Display", self.display), ("storage", "អង្គចងចាំ Memory", self.ram),
                ("hard_drive", "ផ្ទុកទិន្នន័យ Storage", self.storage)]
        return [r for r in rows if r[2]]

    @property
    def chips(self):
        """Short spec tags shown on product cards."""
        return [x for x in (self.gpu, self.cpu, self.ram, self.storage) if x]

    @property
    def specs(self):
        """Non-empty spec rows for the detail page."""
        rows = [("Brand", self.brand), ("Model", self.model_number), ("CPU", self.cpu), ("RAM", self.ram),
                ("Storage", self.storage), ("Graphics", self.gpu), ("Display", self.display),
                ("Best for", self.get_usage_display()),
                ("Warranty", f"{self.warranty_months} ខែ" if self.warranty_months else "")]
        return [(k, v) for k, v in rows if v]

    @property
    def short_specs(self):
        return " · ".join(x for x in (self.cpu, self.ram, self.storage) if x)

    def get_absolute_url(self):
        return reverse("store:product_detail", args=[self.slug])


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/gallery/")
    alt = models.CharField(max_length=150, blank=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return f"{self.product} #{self.pk}"


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending (awaiting payment)"
        PAID = "paid", "Paid (verified)"
        SHIPPED = "shipped", "Shipped (dispatched)"
        DELIVERED = "delivered", "Delivered (completed)"
        CANCELLED = "cancelled", "Cancelled"

    class Payment(models.TextChoices):
        COD = "cod", "Cash on Delivery"
        CARD = "card", "Card / Digital Payment"

    # Strict state machine: current status -> allowed next statuses
    TRANSITIONS = {
        Status.PENDING: {Status.PAID, Status.CANCELLED},
        Status.PAID: {Status.SHIPPED, Status.CANCELLED},
        Status.SHIPPED: {Status.DELIVERED},
        Status.DELIVERED: set(),
        Status.CANCELLED: set(),
    }

    user = models.ForeignKey("auth.User", null=True, blank=True, on_delete=models.SET_NULL)
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    address = models.TextField()
    payment_method = models.CharField(max_length=10, choices=Payment.choices, default=Payment.COD)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk}"

    @property
    def total(self):
        return sum(item.cost for item in self.items.all())

    def clean(self):
        """Reject illegal status jumps (runs in Django Admin forms)."""
        if self.pk:
            old = Order.objects.filter(pk=self.pk).values_list("status", flat=True).first()
            if old and old != self.status and self.status not in self.TRANSITIONS[old]:
                raise ValidationError(
                    {"status": f"Cannot move an order from '{old}' to '{self.status}'."}
                )

    def save(self, *args, **kwargs):
        with transaction.atomic():
            old = None
            if self.pk:
                old = (Order.objects.select_for_update()
                       .filter(pk=self.pk).values_list("status", flat=True).first())
            super().save(*args, **kwargs)
            # Cancelling restores stock automatically (exactly once).
            if old and old != self.Status.CANCELLED and self.status == self.Status.CANCELLED:
                for item in self.items.all():
                    Product.objects.filter(pk=item.product_id).update(
                        stock=F("stock") + item.quantity
                    )


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    price = models.DecimalField(max_digits=10, decimal_places=2)  # snapshot at purchase time
    quantity = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.quantity} x {self.product}"

    @property
    def cost(self):
        return self.price * self.quantity
