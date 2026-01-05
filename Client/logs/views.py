from datetime import date
from django.db.models import Sum, Count, Max

import json
from django.db.models import Sum, Count
from django.shortcuts import render
from django.utils import timezone

from .models import PrintJob
import csv
import json
from datetime import date

from django.db.models import Sum, Count
from django.db.models.functions import TruncDate, TruncMonth
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from .models import PrintJob

from datetime import date, datetime
from django.utils import timezone
from django.contrib.auth.decorators import login_required

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.db import transaction
from django.core.paginator import Paginator

from openpyxl import load_workbook

from .models import ADUser
from .forms import ADUserForm, UploadExcelForm

# from datetime import date
# from django.utils import timezone

# def _apply_date_filter(qs, request):
#     range_key = request.GET.get("range", "all")
#     start_date = request.GET.get("start")
#     end_date = request.GET.get("end")

#     # Custom date range overrides preset
#     if start_date or end_date:
#         if start_date:
#             qs = qs.filter(time_created__date__gte=start_date)
#         if end_date:
#             qs = qs.filter(time_created__date__lte=end_date)
#         return qs

#     now = timezone.now()

#     if range_key == "today":
#         return qs.filter(time_created__date=now.date())
#     elif range_key == "this_month":
#         start = date(now.year, now.month, 1)
#         return qs.filter(time_created__date__gte=start)
#     else:
#         return qs

from datetime import date
from django.utils import timezone

def _apply_date_filter(qs, request):
    range_key = request.GET.get("range", "all")
    start_date = request.GET.get("start")
    end_date = request.GET.get("end")

    # If start or end is given, treat as explicit date range and override preset
    if start_date or end_date:
        if start_date:
            qs = qs.filter(time_created__date__gte=start_date)
        if end_date:
            qs = qs.filter(time_created__date__lte=end_date)
        return qs

    now = timezone.now()

    if range_key == "today":
        return qs.filter(time_created__date=now.date())
    elif range_key == "this_month":
        start = date(now.year, now.month, 1)
        return qs.filter(time_created__date__gte=start)
    else:
        # 'all' or 'date_range' or anything else -> no preset filter
        return qs


import json
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate

from .models import PrintJob

@login_required
def overview_dashboard(request):
    qs = PrintJob.objects.all()
    # qs = _apply_date_filter(qs, request)
    qs = _apply_server_filter(qs, request)
    qs = _apply_date_filter(qs, request)

    servers = PrintServer.objects.filter(enabled=True).order_by("name")
    selected_server = request.GET.get("server") or ""

    range_key = request.GET.get("range", "all")

    # ---- KPIs ----
    total_jobs = qs.count()
    total_pages = qs.aggregate(Sum("pages"))["pages__sum"] or 0
    total_users = (
        qs.exclude(user__isnull=True)
        .exclude(user="")
        .values("user")
        .distinct()
        .count()
    )
    total_printers = (
        qs.exclude(printer__isnull=True)
        .exclude(printer="")
        .values("printer")
        .distinct()
        .count()
    )

    # ---- User-wise distribution (top 10 by pages) ----
    user_stats = (
        qs.values("user")
        .annotate(total_pages=Sum("pages"))
        .order_by("-total_pages")[:10]
    )
    user_labels = [row["user"] or "Unknown" for row in user_stats]
    user_pages = [row["total_pages"] or 0 for row in user_stats]

    # ---- Printer-wise distribution (top 10 by pages) ----
    printer_stats = (
        qs.values("printer")
        .annotate(total_pages=Sum("pages"))
        .order_by("-total_pages")[:10]
    )
    printer_labels = [row["printer"] or "Unknown" for row in printer_stats]
    printer_pages = [row["total_pages"] or 0 for row in printer_stats]

    # ---- Trend: pages per day ----
    trend_stats = (
        qs.annotate(day=TruncDate("time_created"))
        .values("day")
        .annotate(total_pages=Sum("pages"))
        .order_by("day")
    )
    trend_labels = [t["day"].strftime("%Y-%m-%d") for t in trend_stats]
    trend_pages = [t["total_pages"] or 0 for t in trend_stats]
    start_date = request.GET.get("start")
    end_date = request.GET.get("end")

    # Human-friendly label for current filter
    if start_date or end_date:
        range_label = f"Date Range: {start_date or '...'} ? {end_date or '...'}"
    elif range_key == "today":
        range_label = "Today"
    elif range_key == "this_month":
        range_label = "This Month"
    else:
        range_label = "All Time"

    context = {
        "total_jobs": total_jobs,
        "total_pages": total_pages,
        "total_users": total_users,
        "total_printers": total_printers,
        "range_key": range_key,
        "range_label": range_label,

        # For keeping form values
        "request": request,
        "servers": servers,
        "selected_server": selected_server,

        # Chart data JSON
        "user_labels_json": json.dumps(user_labels),
        "user_pages_json": json.dumps(user_pages),
        "printer_labels_json": json.dumps(printer_labels),
        "printer_pages_json": json.dumps(printer_pages),
        "trend_labels_json": json.dumps(trend_labels),
        "trend_pages_json": json.dumps(trend_pages),
    }

    return render(request, "logs/overview_dashboard.html", context)


# def user_analytics(request):
#     range_key = request.GET.get("range", "all")

#     qs = PrintJob.objects.all()
#     qs = _apply_date_filter(qs, request)

#     stats = (
#         qs.values("user")
#         .annotate(
#             total_jobs=Count("id"),
#             total_pages=Sum("pages"),
#             total_size=Sum("size_bytes"),
#         )
#         .order_by("-total_pages")
#     )

#     # prepare data for Chart.js
#     labels = []
#     pages_data = []
#     for row in stats:
#         label = row["user"] or "Unknown"
#         labels.append(label)
#         pages_data.append(row["total_pages"] or 0)

#     context = {
#         "stats": stats,
#         "range_key": range_key,
#         "chart_labels": json.dumps(labels),
#         "chart_pages": json.dumps(pages_data),
#     }
#     return render(request, "logs/user_analytics.html", context)

from django.core.paginator import Paginator
@login_required
def user_analytics(request):
    range_key = request.GET.get("range", "all")

    qs = PrintJob.objects.all()
    qs = _apply_date_filter(qs, request)

    stats = (
        qs.values("user")
        .annotate(
            total_jobs=Count("id"),
            total_pages=Sum("pages"),
            total_size=Sum("size_bytes"),
        )
        .order_by("-total_pages")
    )

    # ---- Pagination ----
    paginator = Paginator(stats, 10)  # 10 users per page
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    labels = [row["user"] or "Unknown" for row in page_obj]
    pages_data = [row["total_pages"] or 0 for row in page_obj]

    context = {
        "stats": page_obj,             # IMPORTANT: page_obj instead of stats
        "page_obj": page_obj,
        "range_key": range_key,
        "chart_labels": json.dumps(labels),
        "chart_pages": json.dumps(pages_data),
        "request": request,
    }
    return render(request, "logs/user_analytics.html", context)

# def printer_analytics(request):
#     range_key = request.GET.get("range", "all")

#     qs = PrintJob.objects.all()
#     qs = _apply_date_filter(qs, request)

#     stats = (
#         qs.values("printer")
#         .annotate(
#             total_jobs=Count("id"),
#             total_pages=Sum("pages"),
#             total_size=Sum("size_bytes"),
#         )
#         .order_by("-total_pages")
#     )

#     labels = []
#     pages_data = []
#     for row in stats:
#         label = row["printer"] or "Unknown"
#         labels.append(label)
#         pages_data.append(row["total_pages"] or 0)

#     context = {
#         "stats": stats,
#         "range_key": range_key,
#         "chart_labels": json.dumps(labels),
#         "chart_pages": json.dumps(pages_data),
#     }
#     return render(request, "logs/printer_analytics.html", context)
@login_required
def printer_analytics(request):
    range_key = request.GET.get("range", "all")

    qs = PrintJob.objects.all()
    qs = _apply_date_filter(qs, request)

    stats = (
        qs.values("printer")
        .annotate(
            total_jobs=Count("id"),
            total_pages=Sum("pages"),
            total_size=Sum("size_bytes"),
        )
        .order_by("-total_pages")
    )

    paginator = Paginator(stats, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    labels = [row["printer"] or "Unknown" for row in page_obj]
    pages_data = [row["total_pages"] or 0 for row in page_obj]

    context = {
        "stats": page_obj,
        "page_obj": page_obj,
        "range_key": range_key,
        "chart_labels": json.dumps(labels),
        "chart_pages": json.dumps(pages_data),
        "request": request,
    }
    return render(request, "logs/printer_analytics.html", context)

@login_required
def user_detail(request, username):
    qs = PrintJob.objects.filter(user=username)

    qs = _apply_date_filter(qs, request)

    paginator = Paginator(qs.order_by("-time_created"), 20)  # 20 logs per page
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "username": username,
        "page_obj": page_obj,
        "range_key": request.GET.get("range", "all"),
        "request": request,
    }
    return render(request, "logs/user_detail.html", context)

# ----------------new------------------
@login_required
def printer_detail(request, printer_name):
    qs = PrintJob.objects.filter(printer=printer_name)
    qs = _apply_date_filter(qs, request)

    paginator = Paginator(qs.order_by("-time_created"), 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "printer_name": printer_name,
        "page_obj": page_obj,
        "range_key": request.GET.get("range", "all"),
        "request": request,
    }
    return render(request, "logs/printer_detail.html", context)

def export_user_csv(request, username):
    qs = PrintJob.objects.filter(user=username)
    qs = _apply_date_filter(qs, request)

    response = HttpResponse(content_type="text/csv")
    filename = f"user_{username}_print_jobs.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow(["Time", "User", "Client", "Printer", "Document", "Pages", "SizeBytes"])

    for job in qs.order_by("-time_created"):
        writer.writerow([
            job.time_created,
            job.user,
            job.client,
            job.printer,
            job.document,
            job.pages,
            job.size_bytes,
        ])

    return response


def export_printer_csv(request, printer_name):
    qs = PrintJob.objects.filter(printer=printer_name)
    qs = _apply_date_filter(qs, request)

    response = HttpResponse(content_type="text/csv")
    filename = f"printer_{printer_name}_print_jobs.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow(["Time", "User", "Client", "Printer", "Document", "Pages", "SizeBytes"])

    for job in qs.order_by("-time_created"):
        writer.writerow([
            job.time_created,
            job.user,
            job.client,
            job.printer,
            job.document,
            job.pages,
            job.size_bytes,
        ])

    return response

@login_required
def trends_view(request):
    group = request.GET.get("group", "daily")  # 'daily' or 'monthly'
    user_filter = request.GET.get("user")

    qs = PrintJob.objects.all()
    qs = _apply_date_filter(qs, request)

    # user filter
    if user_filter:
        qs = qs.filter(user=user_filter)

    # time-grouped trends
    if group == "monthly":
        grouped = (
            qs.annotate(period=TruncMonth("time_created"))
            .values("period")
            .annotate(
                total_pages=Sum("pages"),
                total_jobs=Count("id"),
            )
            .order_by("period")
        )
    else:
        grouped = (
            qs.annotate(period=TruncDate("time_created"))
            .values("period")
            .annotate(
                total_pages=Sum("pages"),
                total_jobs=Count("id"),
            )
            .order_by("period")
        )

    labels = [g["period"].strftime("%Y-%m-%d") for g in grouped]
    pages_data = [g["total_pages"] or 0 for g in grouped]
    jobs_data = [g["total_jobs"] for g in grouped]

    # additional chart: pages by printer in this period/user
    printer_group = (
        qs.values("printer")
        .annotate(total_pages=Sum("pages"))
        .order_by("-total_pages")
    )
    printer_labels = [p["printer"] or "Unknown" for p in printer_group]
    printer_pages = [p["total_pages"] or 0 for p in printer_group]

    # list of users for select box
    users = (
        PrintJob.objects.exclude(user__isnull=True)
        .exclude(user="")
        .values_list("user", flat=True)
        .distinct()
        .order_by("user")
    )

    context = {
        "group": group,
        "range_key": request.GET.get("range", "all"),
        "chart_labels": json.dumps(labels),
        "chart_pages": json.dumps(pages_data),
        "chart_jobs": json.dumps(jobs_data),
        "printer_labels": json.dumps(printer_labels),
        "printer_pages": json.dumps(printer_pages),
        "users": users,
        "selected_user": user_filter or "",
        "request": request,
    }

    return render(request, "logs/trends.html", context)


def export_users_summary_csv(request):
    qs = PrintJob.objects.all()
    qs = _apply_date_filter(qs, request)

    # Annotate with last activity (latest job)
    stats = (
        qs.values("user")
        .annotate(
            total_jobs=Count("id"),
            total_pages=Sum("pages"),
            total_size=Sum("size_bytes"),
            latest_activity=Max("time_created"),      # NEW
        )
        .order_by("-latest_activity")                # DESC by latest print
    )

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=user_distribution.csv"

    writer = csv.writer(response)
    writer.writerow(["User", "TotalJobs", "TotalPages", "TotalSizeBytes", "LatestActivity"])

    for row in stats:
        writer.writerow([
            row["user"] or "Unknown",
            row["total_jobs"],
            row["total_pages"] or 0,
            row["total_size"] or 0,
            row["latest_activity"],
        ])

    return response

from django.http import JsonResponse
from .models import PrintJob, ImportStatus

@login_required
def healthcheck(request):
    status, _ = ImportStatus.objects.get_or_create(name="print_import")
    last_job = PrintJob.objects.order_by("-time_created").first()

    data = {
        "status": "ok",
        "last_run": status.last_run,
        "last_success": status.last_success,
        "last_error": status.last_error,
        "total_runs": status.total_runs,
        "total_success": status.total_success,
        "last_log_time": last_job.time_created if last_job else None,
        "total_jobs": PrintJob.objects.count(),
    }

    # JSON if requested
    if request.GET.get("format") == "json" or "application/json" in request.headers.get("Accept", ""):
        # Django JsonResponse handles datetime via safe default
        return JsonResponse(data)

    # Otherwise render as simple page
    return render(request, "logs/health.html", {"health": data})

@login_required
def jobs_list(request):
    qs = PrintJob.objects.all()
    qs = _apply_date_filter(qs, request)

    paginator = Paginator(qs.order_by("-time_created"), 50)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "logs/jobs_list.html", {
        "page_obj": page_obj,
        "range_key": request.GET.get("range", "all"),
        "request": request,
    })


def export_jobs_csv(request):
    qs = PrintJob.objects.all()
    qs = _apply_date_filter(qs, request)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="all_jobs.csv"'

    writer = csv.writer(response)
    writer.writerow(["Time", "User", "Client", "Printer", "Document", "Pages", "SizeBytes"])

    for job in qs.order_by("-time_created"):
        writer.writerow([
            job.time_created,
            job.user,
            job.client,
            job.printer,
            job.document,
            job.pages,
            job.size_bytes,
        ])

    return response

def export_trends_csv(request):
    group = request.GET.get("group", "daily")
    user_filter = request.GET.get("user")

    qs = PrintJob.objects.all()
    qs = _apply_date_filter(qs, request)

    if user_filter:
        qs = qs.filter(user=user_filter)

    if group == "monthly":
        grouped = (
            qs.annotate(period=TruncMonth("time_created"))
            .values("period")
            .annotate(
                total_pages=Sum("pages"),
                total_jobs=Count("id"),
            )
            .order_by("period")
        )
    else:
        grouped = (
            qs.annotate(period=TruncDate("time_created"))
            .values("period")
            .annotate(
                total_pages=Sum("pages"),
                total_jobs=Count("id"),
            )
            .order_by("period")
        )

    response = HttpResponse(content_type="text/csv")
    filename = "trends"
    if user_filter:
        filename += f"_{user_filter}"
    response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'

    writer = csv.writer(response)
    writer.writerow(["Period", "TotalPages", "TotalJobs"])

    for g in grouped:
        writer.writerow([
            g["period"].strftime("%Y-%m-%d"),
            g["total_pages"] or 0,
            g["total_jobs"],
        ])

    return response

# def export_printers_summary_csv(request):
#     qs = PrintJob.objects.all()
#     qs = _apply_date_filter(qs, request)

#     stats = (
#         qs.values("printer")
#         .annotate(
#             total_jobs=Count("id"),
#             total_pages=Sum("pages"),
#             total_size=Sum("size_bytes"),
#         )
#         .order_by("printer")
#     )

#     range_key = request.GET.get("range", "all")
#     start_date = request.GET.get("start")
#     end_date = request.GET.get("end")

#     filename = "printer_summary"
#     if start_date or end_date:
#         filename += f"_{start_date or 'from'}_to_{end_date or 'now'}"
#     elif range_key == "this_month":
#         filename += "_this_month"
#     elif range_key == "today":
#         filename += "_today"
#     else:
#         filename += "_all"

#     response = HttpResponse(content_type="text/csv")
#     response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'

#     writer = csv.writer(response)
#     writer.writerow(["Printer", "TotalJobs", "TotalPages", "TotalSizeBytes"])

#     for row in stats:
#         writer.writerow([
#             row["printer"] or "",
#             row["total_jobs"],
#             row["total_pages"] or 0,
#             row["total_size"] or 0,
#         ])

#     return response

def export_printers_summary_csv(request):
    qs = PrintJob.objects.all()
    qs = _apply_date_filter(qs, request)

    stats = (
        qs.values("printer")
        .annotate(
            total_jobs=Count("id"),
            total_pages=Sum("pages"),
            total_size=Sum("size_bytes"),
            latest_activity=Max("time_created"),     # NEW
        )
        .order_by("-latest_activity")               # DESC
    )

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=printer_distribution.csv"

    writer = csv.writer(response)
    writer.writerow(["Printer", "TotalJobs", "TotalPages", "TotalSizeBytes", "LatestActivity"])

    for row in stats:
        writer.writerow([
            row["printer"] or "Unknown",
            row["total_jobs"],
            row["total_pages"] or 0,
            row["total_size"] or 0,
            row["latest_activity"],
        ])

    return response

from django.db.models import Sum, Count
from django.db.models.functions import TruncDate, TruncMonth

def export_datewise_usage_csv(request):
    """
    Export datewise usage for the current filters (range / start / end, server).
    One row per job, sorted by time (descending).
    """
    qs = PrintJob.objects.all()
    qs = _apply_server_filter(qs, request)   # ensure same server filter as dashboard
    qs = _apply_date_filter(qs, request)     # same date filter as dashboard

    range_key = request.GET.get("range", "all")
    start_date = request.GET.get("start")
    end_date = request.GET.get("end")

    filename = "datewise_usage"
    if start_date or end_date:
        filename += f"_{start_date or 'from'}_to_{end_date or 'now'}"
    elif range_key == "this_month":
        filename += "_this_month"
    elif range_key == "today":
        filename += "_today"
    else:
        filename += "_all"

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "Date",
        "Time",
        "User",
        "Client",
        "Printer",
        "Document",
        "Pages",
        "SizeBytes",
    ])

    for job in qs.order_by("-time_created"):
        dt = job.time_created
        writer.writerow([
            dt.date().strftime("%Y-%m-%d") if dt else "",
            dt.time().strftime("%H:%M:%S") if dt else "",
            job.user or "Unknown",
            job.client or "",
            job.printer or "",
            job.document or "",
            job.pages or 0,
            job.size_bytes or 0,
        ])

    return response

# ------------------------- AD Users ----------------------------------------
from django.db import models
@staff_member_required
def ad_user_list(request):
    """
    Page shows:
      - Add user form
      - Excel upload form
      - Search + table + pagination
    """
    q = (request.GET.get("q") or "").strip()

    qs = ADUser.objects.all().order_by("name")
    if q:
        qs = qs.filter(models.Q(name__icontains=q) | models.Q(user__icontains=q))

    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "q": q,
        "form": ADUserForm(),
        "upload_form": UploadExcelForm(),
    }
    return render(request, "logs/ad_user_list.html", context)


@staff_member_required
def ad_user_create(request):
    if request.method != "POST":
        return redirect("ad_user_list")

    form = ADUserForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "AD User added successfully.")
    else:
        messages.error(request, "Failed to add AD User. Please check the fields.")
    return redirect("ad_user_list")


@staff_member_required
def ad_user_update(request, pk):
    obj = get_object_or_404(ADUser, pk=pk)

    if request.method == "POST":
        form = ADUserForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "AD User updated successfully.")
        else:
            messages.error(request, "Update failed. Please check the fields.")
        return redirect("ad_user_list")

    # Optional: if you want a separate edit page later
    return redirect("ad_user_list")


@staff_member_required
def ad_user_delete(request, pk):
    if request.method != "POST":
        return redirect("ad_user_list")

    obj = get_object_or_404(ADUser, pk=pk)
    obj.delete()
    messages.success(request, "AD User deleted successfully.")
    return redirect("ad_user_list")


@staff_member_required
def ad_user_upload_excel(request):
    if request.method != "POST":
        return redirect("ad_user_list")

    form = UploadExcelForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, "Please select a valid Excel file.")
        return redirect("ad_user_list")

    f = form.cleaned_data["file"]

    try:
        wb = load_workbook(filename=f, data_only=True)
        ws = wb.active

        # Read headers (row 1)
        headers = []
        for cell in ws[1]:
            headers.append((str(cell.value).strip() if cell.value else "").lower())

        # Expected: name, user
        if "name" not in headers or "user" not in headers:
            messages.error(request, "Excel must have headers: Name, user")
            return redirect("ad_user_list")

        name_idx = headers.index("name") + 1
        user_idx = headers.index("user") + 1

        created = 0
        updated = 0
        skipped = 0

        with transaction.atomic():
            for r in range(2, ws.max_row + 1):
                name_val = ws.cell(row=r, column=name_idx).value
                user_val = ws.cell(row=r, column=user_idx).value

                name = (str(name_val).strip() if name_val else "")
                user = (str(user_val).strip() if user_val else "")

                if not name or not user:
                    skipped += 1
                    continue

                obj, is_created = ADUser.objects.update_or_create(
                    user=user,
                    defaults={"name": name},
                )
                if is_created:
                    created += 1
                else:
                    updated += 1

        messages.success(
            request,
            f"Excel processed successfully. Created={created}, Updated={updated}, Skipped={skipped}."
        )

    except Exception as e:
        messages.error(request, f"Excel import failed: {e}")

    return redirect("ad_user_list")



from collections import defaultdict
from io import BytesIO

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum, Count, Max
from django.db.models.functions import TruncDate

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
    Table, TableStyle, PageBreak, KeepTogether
)

from .models import PrintJob, ADUser
from .forms import UsageReportForm, UserUsageReportForm




from .models import PrintServer

def _apply_server_filter(qs, request):
    server_id = request.GET.get("server")
    if server_id:
        try:
            qs = qs.filter(server_id=int(server_id))
        except ValueError:
            pass
    return qs

from .forms import UsageReportForm, UserUsageReportForm
from django.shortcuts import render, redirect
from django.db.models import Sum, Count, Max
from django.db.models.functions import TruncDate

# make sure you have BOTH forms imported:
# from .forms import UsageReportForm, UserUsageReportForm
from io import BytesIO
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
    Table, TableStyle, PageBreak
)

from .models import PrintJob, ADUser
from .forms import UsageReportForm, UserUsageReportForm

def build_user_choices(server=None):
    """
    Dropdown choices:
      (username, 'Name (username)') if name exists else (username, username)
    """
    qs = PrintJob.objects.exclude(user__isnull=True).exclude(user="")

    if server:
        qs = qs.filter(server=server)

    users = list(qs.values_list("user", flat=True).distinct().order_by("user"))

    ad_map = {
        u.user: (u.name or "").strip()
        for u in ADUser.objects.filter(user__in=users)
    }

    choices = []
    for u in users:
        nm = ad_map.get(u, "")
        label = f"{nm} ({u})" if nm else u
        choices.append((u, label))

    return choices

@login_required
def usage_report_view(request):
    user_choices = build_user_choices()

    if request.method == "POST" and "top_n" in request.POST:
        form = UsageReportForm(request.POST)
        user_form = UserUsageReportForm(user_choices=user_choices)

        if not form.is_valid():
            return render(request, "logs/report_form.html", {"form": form, "user_form": user_form})

        server = form.cleaned_data.get("server")  # ModelChoiceField
        start = form.cleaned_data["start_date"]
        end = form.cleaned_data["end_date"]
        top_n = form.cleaned_data["top_n"]

        qs = PrintJob.objects.filter(
            time_created__date__gte=start,
            time_created__date__lte=end,
        )
        if server:
            qs = qs.filter(server=server)

        top_users_qs = (
            qs.exclude(user__isnull=True)
            .exclude(user="")
            .values("user")
            .annotate(
                total_jobs=Count("id"),
                total_pages=Sum("pages"),
                total_size=Sum("size_bytes"),
                latest_activity=Max("time_created"),
            )
            .order_by("-total_pages")[:top_n]
        )

        usernames = [row["user"] for row in top_users_qs if row["user"]]
        name_map = {
            u.user: (u.name or "").strip()
            for u in ADUser.objects.filter(user__in=usernames)
        }

        user_stats, user_labels, user_pages, top_users_raw = [], [], [], []

        for row in top_users_qs:
            raw_user = (row["user"] or "").strip()
            full_name = name_map.get(raw_user, "").strip()

            # ? only name inside report; fallback to username
            display_user = full_name if full_name else (raw_user or "Unknown")

            total_pages = row["total_pages"] or 0
            total_size_bytes = row["total_size"] or 0
            total_size_mb = round(total_size_bytes / (1024 * 1024), 2)

            user_stats.append({
                "display_user": display_user,
                "raw_user": raw_user,
                "total_jobs": row["total_jobs"],
                "total_pages": total_pages,
                "total_size_mb": total_size_mb,
                "latest_activity": row["latest_activity"],
            })

            user_labels.append(display_user)
            user_pages.append(total_pages)
            top_users_raw.append(raw_user)

        # dates column
        user_dates_map = defaultdict(set)
        if top_users_raw:
            date_rows = (
                qs.filter(user__in=top_users_raw)
                .annotate(day=TruncDate("time_created"))
                .values("user", "day")
                .distinct()
            )
            for r in date_rows:
                if r["user"]:
                    user_dates_map[r["user"]].add(r["day"])

        for row in user_stats:
            dates = user_dates_map.get(row["raw_user"], set())
            row["dates"] = ", ".join(d.strftime("%Y-%m-%d") for d in sorted(dates)) if dates else ""

        # trend
        trend_qs = (
            qs.annotate(day=TruncDate("time_created"))
            .values("day")
            .annotate(total_pages=Sum("pages"), total_jobs=Count("id"))
            .order_by("day")
        )

        trend_stats, trend_labels, trend_pages = [], [], []
        for row in trend_qs:
            day = row["day"]
            pages = row["total_pages"] or 0
            jobs = row["total_jobs"]
            trend_stats.append({"day": day, "total_pages": pages, "total_jobs": jobs})
            trend_labels.append(day.strftime("%Y-%m-%d"))
            trend_pages.append(pages)

        if not user_stats and not trend_stats:
            return render(request, "logs/report_form.html", {"form": form, "user_form": user_form, "no_data": True})

        # charts
        def autopct_func(pct):
            return f"{pct:.1f}%" if pct >= 3 else ""

        user_chart_buf = BytesIO()
        if user_stats:
            fig_u, ax_u = plt.subplots(figsize=(5.5, 5.5))
            wedges, _, autotexts = ax_u.pie(user_pages, labels=None, autopct=autopct_func, startangle=90)
            ax_u.set_title(f"Top {top_n} Users by Pages")
            ax_u.axis("equal")
            for t in autotexts:
                t.set_fontsize(8)

            ax_u.legend(wedges, user_labels, title="Users", loc="center left",
                        bbox_to_anchor=(1, 0.5), fontsize=8)

            plt.tight_layout()
            fig_u.savefig(user_chart_buf, format="png", dpi=150, bbox_inches="tight")
            plt.close(fig_u)
            user_chart_buf.seek(0)

        trend_chart_buf = BytesIO()
        if trend_stats:
            fig_t, ax_t = plt.subplots(figsize=(6, 3))
            ax_t.plot(trend_labels, trend_pages, marker="o")
            ax_t.set_title("Daily Pages Printed")
            ax_t.set_xlabel("Date")
            ax_t.set_ylabel("Pages")
            ax_t.grid(True, linestyle="--", linewidth=0.5)
            plt.xticks(rotation=45, ha="right")
            plt.tight_layout()
            fig_t.savefig(trend_chart_buf, format="png", dpi=150, bbox_inches="tight")
            plt.close(fig_t)
            trend_chart_buf.seek(0)

        # PDF (keep same structure)
        pdf_buf = BytesIO()
        doc = SimpleDocTemplate(
            pdf_buf, pagesize=A4,
            title="Printer Management System - Usage Report",
            topMargin=85, bottomMargin=40, leftMargin=36, rightMargin=36
        )

        styles = getSampleStyleSheet()
        normal = styles["Normal"]

        title_style = styles["Title"].clone("TitleBlue")
        title_style.textColor = colors.HexColor("#0056b3")

        heading_style = styles["Heading2"].clone("HeadingBlue")
        heading_style.textColor = colors.HexColor("#0077cc")

        dates_style = ParagraphStyle("DatesSmall", parent=normal, fontSize=8, leading=9)

        header_line_1 = "Printer Management System"
        server_label = server.name if server else "All Servers"
        header_line_2 = f"Overall Usage Report | Server: {server_label} | Date Range: {start:%Y-%m-%d} to {end:%Y-%m-%d}"

        def draw_page_header(canvas, doc_):
            canvas.saveState()
            canvas.setFont("Helvetica-Bold", 11)
            canvas.drawString(doc_.leftMargin, A4[1] - 40, header_line_1)
            canvas.setFont("Helvetica", 9)
            canvas.drawString(doc_.leftMargin, A4[1] - 55, header_line_2)
            canvas.setStrokeColor(colors.lightgrey)
            canvas.line(doc_.leftMargin, A4[1] - 62, A4[0] - doc_.rightMargin, A4[1] - 62)
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.grey)
            canvas.drawRightString(A4[0] - doc_.rightMargin, 20, f"Page {canvas.getPageNumber()}")
            canvas.restoreState()

        story = []
        story.append(Paragraph("Printer Management System", title_style))
        story.append(Spacer(1, 6))
        story.append(Paragraph("Overall Usage Report", heading_style))
        story.append(Spacer(1, 10))
        story.append(Paragraph(f"Generated at: {timezone.now():%Y-%m-%d %H:%M:%S}", normal))
        story.append(Spacer(1, 12))

        # ===== Top users (FIX: no KeepTogether wrapping the big table) =====
        if user_stats:
            # keep only heading + chart together (small)
            story.append(KeepTogether([
                Paragraph(f"Top {top_n} users by pages printed", heading_style),
                Spacer(1, 6),
                RLImage(user_chart_buf, width=320, height=320),
                Spacer(1, 10),
                Paragraph("Summary table (top users)", heading_style),
                Spacer(1, 4),
            ]))

            user_table_data = [["NO.", "User", "Total Jobs", "Total Pages", "Size (MB)", "Dates"]]
            for i, row in enumerate(user_stats, start=1):
                user_table_data.append([
                    i,
                    row["display_user"],
                    row["total_jobs"],
                    row["total_pages"],
                    row["total_size_mb"],
                    Paragraph(row["dates"], dates_style),
                ])

            user_table = Table(user_table_data, repeatRows=1, colWidths=[25, 160, 55, 60, 70, 140])
            user_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("ALIGN", (0, 0), (0, -1), "RIGHT"),
                ("ALIGN", (2, 1), (4, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
            ]))
            story.append(user_table)
            story.append(Spacer(1, 16))

        # ===== Daily trend =====
        if trend_stats:
            story.append(PageBreak())
            story.append(Paragraph("Daily trend of pages printed", heading_style))
            story.append(Spacer(1, 6))
            story.append(RLImage(trend_chart_buf, width=380, height=190))
            story.append(Spacer(1, 10))
            story.append(Paragraph("Daily summary (sorted by pages)", heading_style))
            story.append(Spacer(1, 4))

            trend_table_data = [["Date", "Total Pages", "Total Jobs"]]
            for row in sorted(trend_stats, key=lambda r: r["total_pages"], reverse=True):
                trend_table_data.append([row["day"].strftime("%Y-%m-%d"), row["total_pages"], row["total_jobs"]])

            trend_table = Table(trend_table_data, repeatRows=1)
            trend_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
            ]))
            story.append(trend_table)

        doc.build(story, onFirstPage=draw_page_header, onLaterPages=draw_page_header)

        pdf_buf.seek(0)
        filename = f"printer_report_{start}_{end}.pdf"
        response = HttpResponse(pdf_buf.read(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    # GET
    form = UsageReportForm()
    user_form = UserUsageReportForm(user_choices=user_choices)
    return render(request, "logs/report_form.html", {"form": form, "user_form": user_form})

@login_required
def user_usage_report_view(request):
    if request.method != "POST":
        return redirect("usage_report")

    # Step 1: bind form first (to read selected server)
    temp_form = UserUsageReportForm(request.POST, user_choices=build_user_choices())

    if not temp_form.is_valid():
        overall_form = UsageReportForm()
        return render(request, "logs/report_form.html", {"form": overall_form, "user_form": temp_form})

    server = temp_form.cleaned_data.get("server")

    # Step 2: rebuild choices based on selected server (important)
    user_choices = build_user_choices(server=server)
    user_form = UserUsageReportForm(request.POST, user_choices=user_choices)

    if not user_form.is_valid():
        overall_form = UsageReportForm()
        return render(request, "logs/report_form.html", {"form": overall_form, "user_form": user_form})

    username = user_form.cleaned_data["user"]
    start = user_form.cleaned_data["start_date"]
    end = user_form.cleaned_data["end_date"]

    qs = PrintJob.objects.filter(
        user=username,
        time_created__date__gte=start,
        time_created__date__lte=end,
    )
    if server:
        qs = qs.filter(server=server)

    if not qs.exists():
        overall_form = UsageReportForm()
        return render(request, "logs/report_form.html", {"form": overall_form, "user_form": user_form, "no_data": True})

    # Name mapping (Name only in report)
    ad_obj = ADUser.objects.filter(user=username).first()
    display_name = (ad_obj.name.strip() if ad_obj and ad_obj.name else "").strip()
    display_user = display_name if display_name else username

    total_jobs = qs.count()
    total_pages = qs.aggregate(Sum("pages"))["pages__sum"] or 0
    total_size_bytes = qs.aggregate(Sum("size_bytes"))["size_bytes__sum"] or 0
    total_size_mb = round(total_size_bytes / (1024 * 1024), 2)

    first_job = qs.order_by("time_created").first()
    last_job = qs.order_by("-time_created").first()

    printer_qs = (
        qs.exclude(printer__isnull=True).exclude(printer="")
        .values("printer")
        .annotate(total_jobs=Count("id"), total_pages=Sum("pages"))
        .order_by("-total_pages")
    )
    printer_labels = [p["printer"] or "Unknown" for p in printer_qs]
    printer_pages = [p["total_pages"] or 0 for p in printer_qs]

    trend_qs = (
        qs.annotate(day=TruncDate("time_created"))
        .values("day")
        .annotate(total_pages=Sum("pages"), total_jobs=Count("id"))
        .order_by("day")
    )
    trend_stats = [{"day": t["day"], "total_pages": t["total_pages"] or 0, "total_jobs": t["total_jobs"]} for t in trend_qs]
    trend_labels = [t["day"].strftime("%Y-%m-%d") for t in trend_stats]
    trend_pages = [t["total_pages"] for t in trend_stats]

    # Charts
    def autopct(pct): return f"{pct:.1f}%" if pct >= 3 else ""

    pie_buf = BytesIO()
    if printer_pages:
        fig, ax = plt.subplots(figsize=(5.2, 5.2))
        wedges, _, autotexts = ax.pie(printer_pages, labels=None, autopct=autopct, startangle=90)
        ax.axis("equal")
        for t in autotexts: t.set_fontsize(8)
        ax.legend(wedges, printer_labels, title="Printers", loc="center left",
                  bbox_to_anchor=(1, 0.5), fontsize=8)
        plt.tight_layout()
        fig.savefig(pie_buf, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        pie_buf.seek(0)

    line_buf = BytesIO()
    if trend_pages:
        fig, ax = plt.subplots(figsize=(6, 3))
        ax.plot(trend_labels, trend_pages, marker="o")
        ax.set_title("Daily Pages Printed")
        ax.set_xlabel("Date")
        ax.set_ylabel("Pages")
        ax.grid(True, linestyle="--", linewidth=0.5)
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        fig.savefig(line_buf, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        line_buf.seek(0)

    # PDF (same header style)
    pdf_buf = BytesIO()
    doc = SimpleDocTemplate(
        pdf_buf, pagesize=A4,
        topMargin=85, bottomMargin=40, leftMargin=36, rightMargin=36,
        title=f"User Report - {display_user}"
    )

    styles = getSampleStyleSheet()
    header_line_1 = "Printer Management System"
    server_label = server.name if server else "All Servers"
    header_line_2 = f"User Usage Report | Server: {server_label} | Date Range: {start:%Y-%m-%d} to {end:%Y-%m-%d}"

    def draw_page_header(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 11)
        canvas.drawString(doc_.leftMargin, A4[1] - 40, header_line_1)
        canvas.setFont("Helvetica", 9)
        canvas.drawString(doc_.leftMargin, A4[1] - 55, header_line_2)
        canvas.setStrokeColor(colors.lightgrey)
        canvas.line(doc_.leftMargin, A4[1] - 62, A4[0] - doc_.rightMargin, A4[1] - 62)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.grey)
        canvas.drawRightString(A4[0] - doc_.rightMargin, 20, f"Page {canvas.getPageNumber()}")
        canvas.restoreState()

    story = []
    story.append(Paragraph("Printer Management System", styles["Title"]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"User Usage Report: <b>{display_user}</b>", styles["Heading2"]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"Generated at: {timezone.now():%Y-%m-%d %H:%M}<br/>Date Range: {start:%Y-%m-%d} to {end:%Y-%m-%d}",
        styles["Normal"]
    ))
    story.append(Spacer(1, 12))

    kpi_table = Table(
        [
            ["Metric", "Value"],
            ["Total Jobs", total_jobs],
            ["Total Pages", total_pages],
            ["Total Size (MB)", total_size_mb],
            ["First Print", first_job.time_created.strftime("%Y-%m-%d %H:%M") if first_job else ""],
            ["Last Print", last_job.time_created.strftime("%Y-%m-%d %H:%M") if last_job else ""],
        ],
        colWidths=[160, 300],
        repeatRows=1,
    )
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 16))

    if printer_pages:
        story.append(Paragraph("Pages by Printer", styles["Heading2"]))
        story.append(Spacer(1, 6))
        story.append(RLImage(pie_buf, width=300, height=300))
        story.append(Spacer(1, 12))

        printer_table_data = [["#", "Printer", "Total Jobs", "Total Pages"]]
        for i, row in enumerate(printer_qs, start=1):
            printer_table_data.append([i, row["printer"] or "Unknown", row["total_jobs"], row["total_pages"] or 0])

        printer_table = Table(printer_table_data, repeatRows=1, colWidths=[25, 230, 90, 90])
        printer_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("ALIGN", (0, 1), (0, -1), "RIGHT"),
            ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ]))
        story.append(printer_table)

    if trend_pages:
        story.append(PageBreak())
        story.append(Paragraph("Daily Trend of Pages Printed", styles["Heading2"]))
        story.append(Spacer(1, 6))
        story.append(RLImage(line_buf, width=380, height=190))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Daily Summary (sorted by pages)", styles["Heading3"]))
        story.append(Spacer(1, 4))

        trend_table_data = [["Date", "Total Pages", "Total Jobs"]]
        for r in sorted(trend_stats, key=lambda x: x["total_pages"], reverse=True):
            trend_table_data.append([r["day"].strftime("%Y-%m-%d"), r["total_pages"], r["total_jobs"]])

        trend_table = Table(trend_table_data, repeatRows=1, colWidths=[130, 140, 140])
        trend_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ]))
        story.append(trend_table)

    doc.build(story, onFirstPage=draw_page_header, onLaterPages=draw_page_header)
    pdf_buf.seek(0)

    filename = f"user_report_{username}_{start}_{end}.pdf"
    response = HttpResponse(pdf_buf.read(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


# import requests
# from django.conf import settings
# from django.utils.dateparse import parse_datetime
# from django.db.models import Count
# from django.db.models.functions import TruncDate
# from .models import PrintServer, PrintIncidentEvent, IncidentRCASummary
# from .utils.incident_rca import build_rca_from_events
# @login_required
# def incident_refresh(request, printer_name):
#     """
#     Called when user clicks 'Incident Report Analysis' button.
#     Fetches incidents from Flask for the server that owns this printer (or selected server).
#     Stores events + creates RCA summaries.
#     Redirects to incident dashboard page.
#     """
#     server_id = request.GET.get("server")
#     server = None
#     if server_id:
#         try:
#             server = PrintServer.objects.get(id=int(server_id), enabled=True)
#         except Exception:
#             server = None
#     if server is None:
#         # fallback: pick first enabled server
#         server = PrintServer.objects.filter(enabled=True).order_by("name").first()

#     if not server:
#         messages.error(request, "No enabled print server found.")
#         return redirect("printer_analytics")

#     scheme = getattr(settings, "INCIDENT_LOG_API_SCHEME", "https")
#     port = getattr(settings, "INCIDENT_LOG_API_PORT", 9443)
#     path = getattr(settings, "INCIDENT_LOG_API_PATH", "/logs_non307")
#     verify = getattr(settings, "INCIDENT_LOG_API_VERIFY_TLS", False)
#     timeout = getattr(settings, "INCIDENT_LOG_API_TIMEOUT", 20)

#     url = f"{scheme}://{server.host}:{port}{path}"

#     try:
#         r = requests.get(url, params={"max": 500}, verify=verify, timeout=timeout)
#         r.raise_for_status()
#         events = r.json()
#     except Exception as e:
#         messages.error(request, f"Incident fetch failed from {server.host}: {e}")
#         return redirect("printer_analytics")

#     # Store incidents (dedupe by server+record_id)
#     stored = 0
#     for ev in events:
#         event_id = ev.get("EventID")
#         record_id = ev.get("EventRecordID")
#         if record_id is None or event_id is None:
#             continue

#         # extract fields
#         job_id = None
#         printer = None
#         driver = None
#         ud = ev.get("UserData") or {}
#         if isinstance(ud, dict):
#             for payload in ud.values():
#                 if isinstance(payload, dict):
#                     job_id = job_id or payload.get("JobId")
#                     printer = printer or payload.get("Printer") or payload.get("Param1")
#                     driver = driver or payload.get("Driver")

#         obj, created = PrintIncidentEvent.objects.update_or_create(
#             server=server,
#             record_id=record_id,
#             defaults={
#                 "event_id": int(event_id),
#                 "level": ev.get("Level"),
#                 "task": ev.get("Task"),
#                 "opcode": ev.get("Opcode"),
#                 "provider": ev.get("Provider"),
#                 "time_created": parse_datetime(ev.get("TimeCreated")) if ev.get("TimeCreated") else None,
#                 "job_id": str(job_id) if job_id else None,
#                 "printer": printer,
#                 "driver": driver,
#                 "raw": ev,
#             }
#         )
#         if created:
#             stored += 1

#     # Generate RCA from only this printer's events (so dashboard is printer-wise)
#     printer_events_qs = PrintIncidentEvent.objects.filter(server=server, printer=printer_name).order_by("-time_created")[:1000]
#     printer_events = [x.raw for x in printer_events_qs]

#     rcas = build_rca_from_events(printer_events)

#     # Store one latest RCA for this printer (overwrite latest window_end)
#     for x in rcas[:10]:
#         IncidentRCASummary.objects.update_or_create(
#             server=server,
#             scope=x["scope"],
#             printer=x["printer"],
#             window_end=x["window_end"],
#             defaults={
#                 "incident_type": x["incident_type"],
#                 "root_cause": x["root_cause"],
#                 "confidence": x["confidence"],
#                 "evidence": x["evidence"],
#                 "recommended_actions": x["recommended_actions"],
#                 "window_start": x["window_start"],
#             }
#         )

#     messages.success(request, f"Incident logs refreshed. New stored={stored}.")
#     return redirect("incident_dashboard", printer_name=printer_name)


# @login_required
# def incident_dashboard(request, printer_name):
#     """
#     Shows incident charts + RCA for a specific printer.
#     """
#     server_id = request.GET.get("server")
#     qs = PrintIncidentEvent.objects.filter(printer=printer_name)
#     rca_qs = IncidentRCASummary.objects.filter(printer=printer_name).order_by("-created_at")

#     if server_id:
#         try:
#             qs = qs.filter(server_id=int(server_id))
#             rca_qs = rca_qs.filter(server_id=int(server_id))
#         except ValueError:
#             pass

#     # chart 1: event distribution
#     dist = (
#         qs.values("event_id")
#         .annotate(cnt=Count("id"))
#         .order_by("-cnt")
#     )
#     dist_labels = [str(x["event_id"]) for x in dist]
#     dist_counts = [x["cnt"] for x in dist]

#     # chart 2: daily incidents trend
#     trend = (
#         qs.exclude(time_created__isnull=True)
#         .annotate(day=TruncDate("time_created"))
#         .values("day")
#         .annotate(cnt=Count("id"))
#         .order_by("day")
#     )
#     trend_labels = [t["day"].strftime("%Y-%m-%d") for t in trend]
#     trend_counts = [t["cnt"] for t in trend]

#     context = {
#         "printer_name": printer_name,
#         "rcas": rca_qs[:20],
#         "dist_labels_json": json.dumps(dist_labels),
#         "dist_counts_json": json.dumps(dist_counts),
#         "trend_labels_json": json.dumps(trend_labels),
#         "trend_counts_json": json.dumps(trend_counts),
#         "request": request,
#     }
#     return render(request, "logs/incident_dashboard.html", context)

import json
import requests
from io import BytesIO
from datetime import timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.db.models import Count
from django.db.models.functions import TruncDate

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, PageBreak
)

from .models import PrintServer, PrintJob, PrintIncidentEvent, IncidentRCASummary
from .utils.incident_rca import build_rca_from_events


LOW_SUCCESS_THRESHOLD = getattr(settings, "INCIDENT_LOW_SUCCESS_THRESHOLD", 95.0)


@login_required
def incident_refresh(request, printer_name):
    """
    Triggered when user clicks Incident Report button from Printer Analytics row.
    Fetches non-307 events from Flask, stores & builds RCA for that printer.
    No server filter used.
    """
    server = PrintServer.objects.filter(enabled=True).order_by("name").first()
    if not server:
        messages.error(request, "No enabled print server found.")
        return redirect("printer_analytics")

    scheme = getattr(settings, "INCIDENT_LOG_API_SCHEME", "https")
    port = getattr(settings, "INCIDENT_LOG_API_PORT", 9443)
    path = getattr(settings, "INCIDENT_LOG_API_PATH", "/logs_non307")
    verify = getattr(settings, "INCIDENT_LOG_API_VERIFY_TLS", False)
    timeout = getattr(settings, "INCIDENT_LOG_API_TIMEOUT", 20)

    url = f"{scheme}://{server.host}:{port}{path}"

    try:
        r = requests.get(url, params={"max": 1000}, verify=verify, timeout=timeout)
        r.raise_for_status()
        events = r.json()
    except Exception as e:
        messages.error(request, f"Incident fetch failed from {server.host}: {e}")
        return redirect("printer_analytics")

    stored = 0
    for ev in events:
        event_id = ev.get("EventID")
        record_id = ev.get("EventRecordID")
        if record_id is None or event_id is None:
            continue

        job_id = None
        printer = None
        driver = None
        ud = ev.get("UserData") or {}
        if isinstance(ud, dict):
            for payload in ud.values():
                if isinstance(payload, dict):
                    job_id = job_id or payload.get("JobId")
                    printer = printer or payload.get("Printer") or payload.get("Param1")
                    driver = driver or payload.get("Driver")

        obj, created = PrintIncidentEvent.objects.update_or_create(
            server=server,
            record_id=record_id,
            defaults={
                "event_id": int(event_id) if str(event_id).isdigit() else event_id,
                "level": ev.get("Level"),
                "task": ev.get("Task"),
                "opcode": ev.get("Opcode"),
                "provider": ev.get("Provider"),
                "time_created": parse_datetime(ev.get("TimeCreated")) if ev.get("TimeCreated") else None,
                "job_id": str(job_id) if job_id else None,
                "printer": printer,
                "driver": driver,
                "raw": ev,
            }
        )
        if created:
            stored += 1

    # Build RCA for this printer using recent events (7 days)
    w_end = timezone.now()
    w_start = w_end - timedelta(days=7)

    printer_events_qs = (
        PrintIncidentEvent.objects.filter(server=server, printer=printer_name)
        .exclude(time_created__isnull=True)
        .filter(time_created__gte=w_start, time_created__lte=w_end)
        .order_by("-time_created")[:3000]
    )
    printer_events = [x.raw for x in printer_events_qs]

    # job count in same window (from 307 stored jobs table)
    job_count = (
        PrintJob.objects.filter(server=server, printer=printer_name)
        .exclude(time_created__isnull=True)
        .filter(time_created__gte=w_start, time_created__lte=w_end)
        .count()
    )

    rcas = build_rca_from_events(printer_events, job_count_in_window=job_count, window_days=7)

    # store latest RCA rows
    for x in rcas[:10]:
        IncidentRCASummary.objects.update_or_create(
            server=server,
            scope=x["scope"],
            printer=x["printer"],
            window_end=x["window_end"],
            defaults={
                "incident_type": x["incident_type"],
                "root_cause": x["root_cause"],
                "confidence": x["confidence"],
                "severity": x["severity"],
                "success_rate": x["success_rate"],
                "next_failure_probability": x["next_failure_probability"],
                "actionable_recommendation": x["actionable_recommendation"],
                "evidence": x["evidence"],
                "recommended_actions": x["recommended_actions"],
                "window_start": x["window_start"],
                "driver": x.get("driver"),
                "job_id": x.get("job_id"),
            }
        )

    messages.success(request, f"Incident logs refreshed. New stored={stored}.")
    return redirect("incident_dashboard", printer_name=printer_name)


@login_required
def incident_dashboard(request, printer_name):
    """
    Printer-wise incident dashboard: summarized logs + charts + RCA + flags.
    No server filter.
    """
    server = PrintServer.objects.filter(enabled=True).order_by("name").first()
    if not server:
        messages.error(request, "No enabled print server found.")
        return redirect("printer_analytics")

    w_end = timezone.now()
    w_start = w_end - timedelta(days=7)

    qs = (
        PrintIncidentEvent.objects.filter(server=server, printer=printer_name)
        .exclude(time_created__isnull=True)
        .filter(time_created__gte=w_start, time_created__lte=w_end)
    )

    rca_qs = (
        IncidentRCASummary.objects.filter(server=server, printer=printer_name)
        .order_by("-created_at")
    )

    # ---- Summary KPIs ----
    total_incidents = qs.count()
    unique_event_types = qs.values("event_id").distinct().count()
    last_event = qs.order_by("-time_created").first()

    job_count = (
        PrintJob.objects.filter(server=server, printer=printer_name)
        .exclude(time_created__isnull=True)
        .filter(time_created__gte=w_start, time_created__lte=w_end)
        .count()
    )

    success_rate = round((job_count / max(job_count + total_incidents, 1)) * 100.0, 2)
    is_flagged = success_rate < LOW_SUCCESS_THRESHOLD

    # ---- Chart 1: Event distribution ----
    dist = qs.values("event_id").annotate(cnt=Count("id")).order_by("-cnt")[:12]
    dist_labels = [str(x["event_id"]) for x in dist]
    dist_counts = [x["cnt"] for x in dist]

    # ---- Chart 2: Daily trend ----
    trend = (
        qs.annotate(day=TruncDate("time_created"))
        .values("day")
        .annotate(cnt=Count("id"))
        .order_by("day")
    )
    trend_labels = [t["day"].strftime("%Y-%m-%d") for t in trend]
    trend_counts = [t["cnt"] for t in trend]

    # ---- Summarized logs: Top Drivers ----
    top_drivers = (
        qs.exclude(driver__isnull=True).exclude(driver="")
        .values("driver").annotate(cnt=Count("id")).order_by("-cnt")[:5]
    )

    # ---- Last 10 incident rows ----
    last10 = qs.order_by("-time_created")[:10]

    # ---- RCA Top Type Pie (from stored RCA) ----
    type_dist = rca_qs.values("incident_type").annotate(cnt=Count("id")).order_by("-cnt")[:6]
    type_labels = [x["incident_type"] for x in type_dist]
    type_counts = [x["cnt"] for x in type_dist]

    # pick latest RCA for quick fields
    latest_rca = rca_qs.first()
    next_failure_prob = latest_rca.next_failure_probability if latest_rca else 0.0
    severity = latest_rca.severity if latest_rca else "low"

    context = {
        "printer_name": printer_name,
        "window_start": w_start,
        "window_end": w_end,

        "total_incidents": total_incidents,
        "unique_event_types": unique_event_types,
        "job_count": job_count,
        "success_rate": success_rate,
        "low_success_threshold": LOW_SUCCESS_THRESHOLD,
        "is_flagged": is_flagged,
        "next_failure_prob": next_failure_prob,
        "severity": severity,
        "last_event_time": last_event.time_created if last_event else None,

        "rcas": rca_qs[:20],
        "top_drivers": top_drivers,
        "last10": last10,

        "dist_labels_json": json.dumps(dist_labels),
        "dist_counts_json": json.dumps(dist_counts),
        "trend_labels_json": json.dumps(trend_labels),
        "trend_counts_json": json.dumps(trend_counts),

        "type_labels_json": json.dumps(type_labels),
        "type_counts_json": json.dumps(type_counts),
    }
    return render(request, "logs/incident_dashboard.html", context)


@login_required
def incident_report_pdf(request, printer_name):
    """
    One-click PDF report for incident dashboard (7 day window).
    """
    server = PrintServer.objects.filter(enabled=True).order_by("name").first()
    if not server:
        return HttpResponse("No enabled print server found.", status=400)

    w_end = timezone.now()
    w_start = w_end - timedelta(days=7)

    qs = (
        PrintIncidentEvent.objects.filter(server=server, printer=printer_name)
        .exclude(time_created__isnull=True)
        .filter(time_created__gte=w_start, time_created__lte=w_end)
    )

    total_incidents = qs.count()
    job_count = (
        PrintJob.objects.filter(server=server, printer=printer_name)
        .exclude(time_created__isnull=True)
        .filter(time_created__gte=w_start, time_created__lte=w_end)
        .count()
    )
    success_rate = round((job_count / max(job_count + total_incidents, 1)) * 100.0, 2)

    # charts
    dist = qs.values("event_id").annotate(cnt=Count("id")).order_by("-cnt")[:12]
    dist_labels = [str(x["event_id"]) for x in dist]
    dist_counts = [x["cnt"] for x in dist]

    trend = (
        qs.annotate(day=TruncDate("time_created"))
        .values("day").annotate(cnt=Count("id")).order_by("day")
    )
    trend_labels = [t["day"].strftime("%Y-%m-%d") for t in trend]
    trend_counts = [t["cnt"] for t in trend]

    # RCA
    rcas = IncidentRCASummary.objects.filter(server=server, printer=printer_name).order_by("-created_at")[:10]
    latest = rcas.first()
    next_p = latest.next_failure_probability if latest else 0.0
    severity = latest.severity if latest else "low"

    # Create chart images
    bar_buf = BytesIO()
    if dist_labels:
        fig, ax = plt.subplots(figsize=(6, 3))
        ax.bar(dist_labels, dist_counts)
        ax.set_title("Top Incident EventIDs (Count)")
        ax.set_xlabel("EventID")
        ax.set_ylabel("Count")
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        fig.savefig(bar_buf, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        bar_buf.seek(0)

    line_buf = BytesIO()
    if trend_labels:
        fig, ax = plt.subplots(figsize=(6, 3))
        ax.plot(trend_labels, trend_counts, marker="o")
        ax.set_title("Daily Incident Trend")
        ax.set_xlabel("Date")
        ax.set_ylabel("Incidents")
        ax.grid(True, linestyle="--", linewidth=0.5)
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        fig.savefig(line_buf, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        line_buf.seek(0)

    pdf_buf = BytesIO()
    doc = SimpleDocTemplate(
        pdf_buf, pagesize=A4,
        title=f"Incident Report - {printer_name}",
        topMargin=60, bottomMargin=40, leftMargin=36, rightMargin=36
    )

    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    h2 = styles["Heading2"]
    normal = styles["Normal"]
    small = ParagraphStyle("small", parent=normal, fontSize=9, leading=11)

    story = []
    story.append(Paragraph("Printer Management System", title_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"Incident Report: <b>{printer_name}</b>", h2))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"Window: {w_start:%Y-%m-%d %H:%M} to {w_end:%Y-%m-%d %H:%M}", normal))
    story.append(Paragraph(f"Jobs: <b>{job_count}</b> | Incidents: <b>{total_incidents}</b> | Success Rate: <b>{success_rate}%</b>", normal))
    story.append(Paragraph(f"Severity: <b>{severity}</b> | Next Failure Probability (72h): <b>{next_p}</b>", normal))
    story.append(Spacer(1, 10))

    kpi_table = Table([
        ["Metric", "Value"],
        ["Printer", printer_name],
        ["Server", f"{server.name} ({server.host})"],
        ["Jobs in Window", str(job_count)],
        ["Incidents in Window", str(total_incidents)],
        ["Success Rate (%)", str(success_rate)],
        ["Severity", severity],
        ["Next Failure Probability (72h)", str(next_p)],
    ], colWidths=[200, 320])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("GRID", (0,0), (-1,-1), 0.25, colors.grey),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0,0), (-1,0), 6),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 12))

    if dist_labels:
        story.append(Paragraph("Incident Distribution", h2))
        story.append(Spacer(1, 6))
        story.append(RLImage(bar_buf, width=420, height=210))
        story.append(Spacer(1, 12))

    if trend_labels:
        story.append(Paragraph("Incident Trend", h2))
        story.append(Spacer(1, 6))
        story.append(RLImage(line_buf, width=420, height=210))
        story.append(Spacer(1, 12))

    story.append(PageBreak())
    story.append(Paragraph("RCA Summaries (Top)", h2))
    story.append(Spacer(1, 6))

    if rcas:
        table_data = [["Severity", "Type", "Confidence", "Success Rate", "Next Fail Prob", "Actionable Recommendation"]]
        for r in rcas:
            table_data.append([
                r.severity,
                r.incident_type,
                str(r.confidence),
                f"{r.success_rate}%",
                str(r.next_failure_probability),
                r.actionable_recommendation or "",
            ])

        t = Table(table_data, repeatRows=1, colWidths=[60, 120, 70, 80, 80, 150])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
            ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
            ("GRID", (0,0), (-1,-1), 0.25, colors.grey),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("No RCA summaries found. Refresh incidents first.", small))

    doc.build(story)

    pdf_buf.seek(0)
    filename = f"incident_report_{printer_name}_{w_start:%Y%m%d}_{w_end:%Y%m%d}.pdf"
    resp = HttpResponse(pdf_buf.read(), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp
