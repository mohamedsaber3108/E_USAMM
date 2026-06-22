from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.db import connection
from django.core.cache import cache
from django.utils import timezone

# from django.utils import timezone
# from django.db.models import Sum, Count
# from django.db.models.functions import TruncDate
# from api.orders.models import Order
# from django.contrib.auth import get_user_model
# import json
# from datetime import timedelta
# import calendar

# User = get_user_model()


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """
    Health check endpoint for Docker monitoring.
    Checks database and cache connectivity.
    """
    status = {
        "status": "healthy",
        "database": "unknown",
        "cache": "unknown",
        "timestamp": timezone.now().isoformat(),
    }

    # Check database connection
    try:
        connection.ensure_connection()
        status["database"] = "connected"
    except Exception as e:
        status["database"] = f"error: {str(e)}"
        status["status"] = "unhealthy"

    # Check Redis cache
    try:
        cache.set("health_check", "ok", 10)
        if cache.get("health_check") == "ok":
            status["cache"] = "connected"
        else:
            status["cache"] = "error: cache read/write mismatch"
            status["status"] = "degraded"
    except Exception as e:
        status["cache"] = f"error: {str(e)}"
        # Cache failure is not critical, just degraded
        if status["status"] == "healthy":
            status["status"] = "degraded"

    # Return appropriate HTTP status code
    http_status = 200 if status["status"] == "healthy" else 503

    return Response(status, status=http_status)


# def dashboard_callback(request, context):
#     now = timezone.now()
#     this_month = now.month
#     this_year = now.year

#     # Get start and end of current month
#     start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
#     end_of_month = start_of_month.replace(
#         day=calendar.monthrange(this_year, this_month)[1], hour=23, minute=59, second=59
#     )

#     # Calculate this month's orders count
#     months_orders = Order.objects.filter(
#         created_at__month=this_month, created_at__year=this_year
#     ).count()

#     # Calculate this month's revenue
#     months_revenue = (
#         Order.objects.filter(
#             created_at__month=this_month,
#             created_at__year=this_year,
#             status__name="delivered",
#             payment_status__name="paid",
#         ).aggregate(total=Sum("total"))["total"]
#         or 0
#     )

#     # Calculate total revenue
#     total_revenue = (
#         Order.objects.filter(
#             status__name="delivered", payment_status__name="paid"
#         ).aggregate(total=Sum("total"))["total"]
#         or 0
#     )

#     # Calculate new signups this month
#     months_signups = User.objects.filter(
#         date_joined__month=this_month, date_joined__year=this_year
#     ).count()

#     # Generate daily revenue data for line chart
#     daily_revenue_data = (
#         Order.objects.filter(
#             created_at__gte=start_of_month,
#             created_at__lte=end_of_month,
#             status__name="delivered",
#             payment_status__name="paid",
#         )
#         .annotate(date=TruncDate("created_at"))
#         .values("date")
#         .annotate(daily_total=Sum("total"))
#         .order_by("date")
#     )

#     # Generate daily orders count data
#     daily_orders_data = (
#         Order.objects.filter(
#             created_at__gte=start_of_month, created_at__lte=end_of_month
#         )
#         .annotate(date=TruncDate("created_at"))
#         .values("date")
#         .annotate(daily_count=Count("id"))
#         .order_by("date")
#     )

#     # Create a complete date range for the month
#     date_range = []
#     current_date = start_of_month
#     while current_date <= end_of_month:
#         date_range.append(current_date.date())
#         current_date += timedelta(days=1)

#     # Create dictionaries for quick lookup
#     revenue_dict = {
#         item["date"]: float(item["daily_total"]) for item in daily_revenue_data
#     }
#     orders_dict = {item["date"]: item["daily_count"] for item in daily_orders_data}

#     revenue_chart_labels = []
#     revenue_chart_data = []
#     orders_chart_data = []

#     for date in date_range:
#         revenue_chart_labels.append(date.strftime("%Y-%m-%d"))
#         revenue_chart_data.append(revenue_dict.get(date, 0))
#         orders_chart_data.append(orders_dict.get(date, 0))

#     revenue_chart_config = {
#         "labels": revenue_chart_labels,
#         "datasets": [
#             {
#                 "label": "Daily Revenue (L.E)",
#                 "data": revenue_chart_data,
#                 "borderColor": "rgb(135, 206, 235)",
#                 "backgroundColor": "rgba(135, 206, 235, 0.2)",
#                 "tension": 0.4,
#                 "fill": True,
#                 "pointRadius": 4,
#                 "pointHoverRadius": 6,
#                 "pointBackgroundColor": "rgb(135, 206, 235)",
#                 "pointBorderColor": "rgb(100, 149, 237)",
#             }
#         ],
#     }

#     context.update(
#         {
#             "months_orders": months_orders,
#             "months_revenue": months_revenue,
#             "total_revenue": total_revenue,
#             "months_signups": months_signups,
#             "custom_variable": "value",
#             # Chart data (converted to JSON strings)
#             "revenue_chart_data": json.dumps(revenue_chart_config),
#         }
#     )

#     return context
