"""Fills the demo shop with 120 days of made-up customers, orders and tickets, and an admin/admin user."""
import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from shop.models import Category, Customer, Order, OrderLine, Product, Ticket

CATALOG = {
    "Coffee": ["Ethiopia Yirgacheffe", "Colombia Huila", "House Espresso", "Decaf Swiss Water", "Kenya AA"],
    "Tea": ["Sencha", "Earl Grey", "Masala Chai", "Jasmine Pearls"],
    "Brewing": ["Pour-over Kettle", "Ceramic Dripper", "Paper Filters", "Hand Grinder", "French Press"],
    "Cups": ["Stoneware Mug", "Glass Tumbler", "Travel Cup"],
    "Gifts": ["Tasting Box", "Gift Card", "Subscription (3 months)"],
}
FIRST = ["Alex", "Sam", "Giulia", "Marco", "Lena", "Noah", "Emma", "Luca", "Sofia", "Omar", "Ines", "Yuki", "Ada", "Tom"]
LAST = ["Rossi", "Bianchi", "Müller", "Smith", "García", "Dubois", "Kowalski", "Silva", "Tanaka", "Novak", "Jensen"]
COUNTRIES = ["IT", "IT", "IT", "DE", "FR", "ES", "GB", "NL", "US", "PT"]
SUBJECTS = ["Where is my order?", "Grinder arrived broken", "Change shipping address", "Refund request",
            "Subscription question", "Wrong item received", "Invoice needed", "Discount code not working"]


class Command(BaseCommand):
    help = "Create demo data (and the admin/admin superuser)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=120)
        parser.add_argument("--seed", type=int, default=7)

    @transaction.atomic
    def handle(self, *args, **options):
        rng = random.Random(options["seed"])
        now = timezone.now()
        OrderLine.objects.all().delete()
        Order.objects.all().delete()
        Ticket.objects.all().delete()
        Customer.objects.all().delete()
        Product.objects.all().delete()
        Category.objects.all().delete()
        user_model = get_user_model()
        if not user_model.objects.filter(username="admin").exists():
            user_model.objects.create_superuser("admin", "admin@example.com", "admin", first_name="Ada")

        products = []
        for category_name, names in CATALOG.items():
            category = Category.objects.create(name=category_name)
            for name in names:
                price = Decimal(rng.choice([6, 9, 12, 14, 18, 24, 39, 59, 89]))
                products.append(Product.objects.create(
                    name=name, category=category, price=price, cost=(price * Decimal("0.55")).quantize(Decimal("0.01")),
                    stock=rng.choice([0, 2, 3, 8, 14, 30, 60, 120]), active=rng.random() > 0.08))
        customers = []
        for index in range(160):
            first, last = rng.choice(FIRST), rng.choice(LAST)
            customers.append(Customer.objects.create(
                name=f"{first} {last}", email=f"{first.lower()}.{last.lower()}{index}@example.com",
                country=rng.choice(COUNTRIES), joined_at=now - timedelta(days=rng.randint(0, options["days"] + 200))))

        for day in range(options["days"], -1, -1):
            weekday_boost = 1.3 if (now - timedelta(days=day)).weekday() in (4, 5) else 1.0
            trend = 1 + (options["days"] - day) / options["days"] * 0.6
            for _ in range(int(rng.randint(3, 9) * weekday_boost * trend)):
                created = now - timedelta(days=day, hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
                if created > now:
                    created = now - timedelta(minutes=rng.randint(1, 30))
                status = rng.choices(["shipped", "paid", "refunded", "pending"], [70, 18, 5, 7])[0]
                if day > 3 and status == "pending":
                    status = "shipped"
                order = Order.objects.create(customer=rng.choice(customers), status=status, created_at=created)
                total = Decimal(0)
                for product in rng.sample(products, rng.randint(1, 3)):
                    quantity = rng.choice([1, 1, 1, 2, 3])
                    OrderLine.objects.create(order=order, product=product, quantity=quantity, price=product.price)
                    total += product.price * quantity
                order.total = total
                order.save(update_fields=["total"])
        for index in range(40):
            Ticket.objects.create(customer=rng.choice(customers), subject=rng.choice(SUBJECTS),
                                  priority=rng.choices(["low", "normal", "urgent"], [30, 60, 10])[0],
                                  open=index < 14, created_at=now - timedelta(hours=rng.randint(1, 24 * 30)))
        self.stdout.write(self.style.SUCCESS(
            f"{Order.objects.count()} orders, {len(customers)} customers, {len(products)} products. Log in as admin / admin."))
