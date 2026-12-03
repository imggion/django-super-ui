from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone


@pytest.fixture
def admin_user(db, django_user_model):
    return django_user_model.objects.create_superuser("boss", "boss@example.com", "pw", first_name="Ada")


@pytest.fixture
def staff_user(db, django_user_model):
    return django_user_model.objects.create_user("staff", "staff@example.com", "pw", is_staff=True)


@pytest.fixture
def admin_client(client, admin_user):
    client.force_login(admin_user)
    return client


@pytest.fixture
def shop(db):
    from shop.models import Category, Customer, Order, OrderLine, Product, Ticket

    now = timezone.now()
    coffee = Category.objects.create(name="Coffee")
    tea = Category.objects.create(name="Tea")
    beans = Product.objects.create(name="Beans", category=coffee, price=Decimal("12"), cost=Decimal("6"), stock=3)
    leaves = Product.objects.create(name="Leaves", category=tea, price=Decimal("8"), cost=Decimal("3"), stock=50)
    customer = Customer.objects.create(name="Ada Rossi", email="ada@example.com", country="IT", joined_at=now)
    for days, status in ((0, "paid"), (1, "shipped"), (3, "refunded"), (10, "pending")):
        order = Order.objects.create(customer=customer, status=status, created_at=now - timedelta(days=days))
        OrderLine.objects.create(order=order, product=beans, quantity=2, price=beans.price)
        OrderLine.objects.create(order=order, product=leaves, quantity=1, price=leaves.price)
        order.total = Decimal("32")
        order.save()
    Ticket.objects.create(customer=customer, subject="Where is it?", priority="urgent", created_at=now)
    return {"customer": customer, "beans": beans}
