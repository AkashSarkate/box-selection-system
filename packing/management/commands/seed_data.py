from django.core.management.base import BaseCommand
from packing.models import Box, Product, Order, OrderItem


class Command(BaseCommand):
    help = "Seed standard shipping boxes and sample product catalog."

    def handle(self, *args, **options):
        self.stdout.write("Seeding Box Inventory...")
        boxes_data = [
            {"name": "Small Mailer Box", "code": "BOX-SML-01", "length": 20.0, "width": 15.0, "height": 8.0, "max_weight": 3.0, "cost": 0.95},
            {"name": "Medium Shipping Box", "code": "BOX-MED-01", "length": 30.0, "width": 20.0, "height": 15.0, "max_weight": 7.5, "cost": 1.85},
            {"name": "Large Cargo Box", "code": "BOX-LRG-01", "length": 45.0, "width": 35.0, "height": 25.0, "max_weight": 15.0, "cost": 3.40},
            {"name": "Extra Large Heavy Duty Box", "code": "BOX-XL-01", "length": 60.0, "width": 45.0, "height": 40.0, "max_weight": 30.0, "cost": 5.90},
            {"name": "Slim Flat Envelope Box", "code": "BOX-FLAT-01", "length": 38.0, "width": 28.0, "height": 5.0, "max_weight": 2.5, "cost": 1.10},
        ]

        for b in boxes_data:
            Box.objects.update_or_create(code=b["code"], defaults=b)

        self.stdout.write("Seeding Product Catalog...")
        products_data = [
            {"name": "Wireless Noise-Canceling Headphones", "sku": "AUDIO-HEAD-001", "length": 18.0, "width": 12.0, "height": 7.0, "weight": 0.45, "is_fragile": False},
            {"name": "Ceramic Artisan Coffee Mug", "sku": "HOME-MUG-002", "length": 12.0, "width": 10.0, "height": 11.0, "weight": 0.50, "is_fragile": True},
            {"name": "Pro Gaming Laptop 15-inch", "sku": "TECH-LAPTOP-003", "length": 36.0, "width": 25.0, "height": 3.0, "weight": 2.40, "is_fragile": True},
            {"name": "RGB Mechanical Keyboard", "sku": "TECH-KEYB-004", "length": 44.0, "width": 14.0, "height": 4.0, "weight": 1.10, "is_fragile": False},
            {"name": "Insulated Stainless Water Bottle", "sku": "SPORT-BOTTLE-005", "length": 26.0, "width": 8.0, "height": 8.0, "weight": 0.65, "is_fragile": False},
            {"name": "27-inch 4K UHD Desktop Monitor", "sku": "TECH-MONITOR-006", "length": 62.0, "width": 40.0, "height": 15.0, "weight": 6.80, "is_fragile": True},
        ]

        created_products = {}
        for p in products_data:
            obj, _ = Product.objects.update_or_create(sku=p["sku"], defaults=p)
            created_products[p["sku"]] = obj

        self.stdout.write("Seeding Sample Orders...")
        if not Order.objects.exists():
            ord1 = Order.objects.create(order_number="ORD-1001", customer_name="Alice Smith")
            OrderItem.objects.create(order=ord1, product=created_products["AUDIO-HEAD-001"], quantity=1)
            OrderItem.objects.create(order=ord1, product=created_products["HOME-MUG-002"], quantity=2)

            ord2 = Order.objects.create(order_number="ORD-1002", customer_name="Bob Johnson")
            OrderItem.objects.create(order=ord2, product=created_products["TECH-LAPTOP-003"], quantity=1)
            OrderItem.objects.create(order=ord2, product=created_products["TECH-KEYB-004"], quantity=1)

        self.stdout.write(self.style.SUCCESS("Database successfully seeded with box inventory and products!"))
