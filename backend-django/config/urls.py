from django.contrib import admin
from django.urls import path, re_path

from core.api.errors import not_found
from core.api.health import health
from core.api.auth import me
from core.api import cash, reports

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health", health, name="health"),
    path("api/auth/me", me, name="auth-me"),
    path("api/cash/movements", cash.movements),
    path("api/cash/expenses", cash.expenses),
    path("api/cash/summary", cash.summary),
    path("api/cash/closings", cash.closings),
    path("api/cash/closings/<int:closing_id>", cash.closing_detail),
    path("api/reports/profits", reports.profits),
    path("api/reports/profits/details", reports.profit_details),
    path("api/reports/inventory", reports.inventory),
    path("api/reports/inventory/details", reports.inventory_details),
    path("api/reports/inventory/movements", reports.inventory_movements),
    path("api/reports/financial", reports.financial),
    path("api/reports/financial/details", reports.financial_details),
    path("api/reports/financial/closings/<int:closing_id>", reports.financial_closing),
    # JSON también con DEBUG=True para rutas API inexistentes.
    re_path(r"^api(?:/.*)?$", not_found),
]
handler400 = "core.api.errors.bad_request"
handler403 = "core.api.errors.permission_denied"
handler404 = "core.api.errors.not_found"
handler500 = "core.api.errors.server_error"
