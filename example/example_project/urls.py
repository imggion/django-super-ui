from django.contrib import admin
from django.urls import include, path

from shop.views import SalesReport

urlpatterns = [
    path("admin/reports/sales/", SalesReport.as_view(), name="shop_sales_report"),
    path("admin/", include("super_ui.urls")),
    path("admin/", admin.site.urls),
]
