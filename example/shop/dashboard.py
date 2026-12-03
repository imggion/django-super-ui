"""The demo's home widgets: each returns its template's context, or None to stay hidden."""
from decimal import Decimal

from django.db.models import Count, F, Sum
from django.urls import reverse
from django.utils.translation import gettext as _

from super_ui import charts, periods
from super_ui.dashboard import widget

from .models import Order, OrderLine, Product, Ticket


def money(value):
    return f"€{charts.number(Decimal(value or 0).quantize(Decimal('1')), 0)}"


def _orders(period):
    return Order.objects.filter(created_at__gte=period["start"])


@widget("shop/widgets/numbers.html", width="full", order=10)
def numbers(request, period):
    paid = _orders(period).exclude(status__in=["refunded", "pending"])
    rows = periods.grouped(Order.objects.exclude(status__in=["refunded", "pending"]), "created_at", period,
                           revenue=Sum("total"), orders=Count("id"))
    series = periods.series(period, rows, revenue="revenue", orders="orders")
    revenue = paid.aggregate(v=Sum("total"))["v"] or 0
    count = paid.count()
    refunds = _orders(period).filter(status="refunded").count()
    orders_url = reverse("admin:shop_order_changelist")
    return {"stats": [
        {"label": _("Revenue"), "value": money(revenue), "note": period["since"], "url": orders_url,
         "spark": charts.sparkline([p["revenue"] for p in series])},
        {"label": _("Orders"), "value": charts.number(count), "note": _("paid or shipped"), "url": orders_url,
         "spark": charts.sparkline([p["orders"] for p in series], tone="s3")},
        {"label": _("Average order"), "value": money(revenue / count if count else 0), "note": _("per paid order")},
        {"label": _("Refunds"), "value": charts.number(refunds), "tone": "bad" if refunds else None,
         "note": _("orders refunded"), "url": f"{orders_url}?status__exact=refunded"},
    ]}


@widget("shop/widgets/revenue.html", width="two-thirds", order=20)
def revenue(request, period):
    rows = periods.grouped(Order.objects.all(), "created_at", period,
                           paid=Sum("total", filter=~_status("refunded") & ~_status("pending")),
                           refunded=Sum("total", filter=_status("refunded")))
    points = periods.series(period, rows, paid="paid", refunded="refunded")
    return {"chart": charts.bars(points, [
        charts.Series("paid", _("Paid"), "primary", money),
        charts.Series("refunded", _("Refunded"), "muted", money),
    ], label=_("Revenue per day"), ticks=True, height=180)}


def _status(value):
    from django.db.models import Q

    return Q(status=value)


@widget("shop/widgets/by_category.html", width="third", order=30)
def by_category(request, period):
    rows = (OrderLine.objects.filter(order__created_at__gte=period["start"]).exclude(order__status="refunded")
            .values("product__category__name").annotate(value=Sum(F("price") * F("quantity"))).order_by("-value"))
    items = [{"label": row["product__category__name"], "value": row["value"]} for row in rows[:6]]
    if not items:
        return None
    return {"chart": charts.donut(items, label=_("Revenue by category"), format=money, legend=False, size=180),
            "legend": charts.legend([(item["label"], charts.SLOTS[i]) for i, item in enumerate(items)])}


@widget("shop/widgets/top_products.html", width="half", order=40)
def top_products(request, period):
    rows = (OrderLine.objects.filter(order__created_at__gte=period["start"]).exclude(order__status="refunded")
            .values("product_id", "product__name").annotate(value=Sum(F("price") * F("quantity")), units=Sum("quantity"))
            .order_by("-value")[:7])
    product_url = reverse("admin:shop_product_changelist")
    return {"chart": charts.meters([
        {"label": row["product__name"], "value": row["value"], "note": _("%(n)s sold") % {"n": row["units"]},
         "url": f"{product_url}{row['product_id']}/change/"} for row in rows
    ], format=money)}


@widget("shop/widgets/attention.html", width="half", order=50, permission="shop.view_ticket")
def attention(request, period):
    urgent = Ticket.objects.filter(open=True, priority="urgent").count()
    open_tickets = Ticket.objects.filter(open=True).count()
    low_stock = Product.objects.filter(active=True, stock__lt=5).count()
    pending = Order.objects.filter(status="pending").count()
    tickets_url = reverse("admin:shop_ticket_changelist")
    return {"items": [
        {"label": _("Urgent tickets"), "hint": _("open and marked urgent"), "value": urgent,
         "tone": "bad" if urgent else None, "url": f"{tickets_url}?open__exact=1&priority__exact=urgent"},
        {"label": _("Open tickets"), "hint": _("waiting for an answer"), "value": open_tickets,
         "tone": "warn" if open_tickets > 10 else None, "url": f"{tickets_url}?open__exact=1"},
        {"label": _("Low stock"), "hint": _("active products with fewer than 5 left"), "value": low_stock,
         "tone": "warn" if low_stock else None, "url": reverse("admin:shop_product_changelist") + "?active__exact=1"},
        {"label": _("Pending orders"), "hint": _("not paid yet"), "value": pending,
         "url": reverse("admin:shop_order_changelist") + "?status__exact=pending"},
    ]}
