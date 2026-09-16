from django.db import models


class Product(models.Model):
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=50, unique=True)
    length = models.FloatField(help_text="Length in centimeters (cm)")
    width = models.FloatField(help_text="Width in centimeters (cm)")
    height = models.FloatField(help_text="Height in centimeters (cm)")
    weight = models.FloatField(help_text="Weight in kilograms (kg)")
    is_fragile = models.BooleanField(default=False, help_text="Requires cushioning buffer")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.sku})"

    @property
    def volume(self) -> float:
        return self.length * self.width * self.height

    @property
    def dimensions_tuple(self) -> tuple[float, float, float]:
        return (self.length, self.width, self.height)


class Box(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)
    length = models.FloatField(help_text="Internal length in centimeters (cm)")
    width = models.FloatField(help_text="Internal width in centimeters (cm)")
    height = models.FloatField(help_text="Internal height in centimeters (cm)")
    max_weight = models.FloatField(help_text="Maximum load capacity in kilograms (kg)")
    cost = models.DecimalField(max_digits=10, decimal_places=2, help_text="Box cost")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Boxes"
        ordering = ["cost", "max_weight"]

    def __str__(self):
        return f"{self.name} [{self.code}] - ${self.cost}"

    @property
    def volume(self) -> float:
        return self.length * self.width * self.height

    @property
    def dimensions_tuple(self) -> tuple[float, float, float]:
        return (self.length, self.width, self.height)


class Order(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending Selection"),
        ("PACKED", "Packed"),
        ("SHIPPED", "Shipped"),
    ]

    order_number = models.CharField(max_length=100, unique=True)
    customer_name = models.CharField(max_length=200, default="Guest Customer")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.order_number}"

    @property
    def total_weight(self) -> float:
        return sum(item.product.weight * item.quantity for item in self.items.all())

    @property
    def total_volume(self) -> float:
        return sum(item.product.volume * item.quantity for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.quantity}x {self.product.name} (Order {self.order.order_number})"


class PackingRecommendation(models.Model):
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True)
    selected_box = models.ForeignKey(Box, on_delete=models.SET_NULL, null=True, blank=True)
    is_fit_found = models.BooleanField(default=True)
    total_weight = models.FloatField()
    total_volume = models.FloatField()
    volume_utilization = models.FloatField(help_text="Percentage 0-100%")
    ai_explanation = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        box_str = self.selected_box.name if self.selected_box else "No Fit"
        return f"Rec: Box={box_str} (Order={self.order_id})"
