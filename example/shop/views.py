"""A custom page inside the admin shell: tabs, a split bar, a summary, a donut and a table."""
from decimal import Decimal

from django.db.models import Count, F, Sum
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from super_ui import charts, periods
from super_ui.views import AdminPageView

from .dashboard import money
from .models import Customer, Order, OrderLine


class SalesReport(AdminPageView):
    template_name = "admin/shop/sales_report.html"
    title = gettext_lazy("Sales report")
    permission = "shop.view_order"

    def get_context_data(self, **kwargs):
        period = periods.from_request(self.request)
        lines = OrderLine.objects.filter(order__created_at__gte=period["start"]).exclude(order__status="refunded")
        revenue = lines.aggregate(v=Sum(F("price") * F("quantity")))["v"] or Decimal(0)
        cost = lines.aggregate(v=Sum(F("product__cost") * F("quantity")))["v"] or Decimal(0)
        margin = revenue - cost
        categories = (lines.values("product__category__name").annotate(value=Sum(F("price") * F("quantity")))
                      .order_by("-value"))
        countries = (Order.objects.filter(created_at__gte=period["start"]).exclude(status="refunded")
                     .values("customer__country").annotate(value=Sum("total")).order_by("-value"))
        customers = (Customer.objects.filter(orders__created_at__gte=period["start"])
                     .annotate(spent=Sum("orders__total"), orders_count=Count("orders")).order_by("-spent")[:10])
        return {
            **super().get_context_data(**kwargs),
            "period": period,
            "period_choices": periods.choices(),
            "margin": margin, "margin_text": money(margin),
            "margin_share": f"{margin / revenue * 100:.0f}%" if revenue else "—",
            "split": charts.split([
                {"label": _("Product cost"), "value": cost, "tone": "muted"},
                {"label": _("Margin"), "value": max(margin, 0), "tone": "good"},
            ], label=_("Revenue split into cost and margin"), format=money),
            "summary": [{"label": _("Revenue"), "value": money(revenue)},
                        {"label": _("Product cost"), "value": f"−{money(cost)}"}],
            "categories": charts.donut([{"label": r["product__category__name"], "value": r["value"], "icon": "tag"}
                                        for r in categories], label=_("Revenue by category"), format=money),
            "countries": charts.meters([{"label": r["customer__country"], "value": r["value"]} for r in countries],
                                       format=money),
            "customers": customers,
        }
