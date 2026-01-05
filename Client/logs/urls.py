from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
urlpatterns = [
    path("dashboard/", views.overview_dashboard, name="overview_dashboard"),
    path("analytics/users/", views.user_analytics, name="user_analytics"),
    path("analytics/printers/", views.printer_analytics, name="printer_analytics"),
    path("user/<str:username>/", views.user_detail, name="user_detail"),
    path("printer/<str:printer_name>/", views.printer_detail, name="printer_detail"),  # NEW
    path("user/<str:username>/export/csv/", views.export_user_csv, name="export_user_csv"),
    path("printer/<str:printer_name>/export/csv/", views.export_printer_csv, name="export_printer_csv"),
    path("trends/", views.trends_view, name="trends_view"),
    path("analytics/users/export/csv/", views.export_users_summary_csv, name="export_users_summary_csv"),
    path("health/", views.healthcheck, name="healthcheck"),
    path("jobs/", views.jobs_list, name="jobs_list"),
    path("jobs/export/csv/", views.export_jobs_csv, name="export_jobs_csv"),
    path("trends/", views.trends_view, name="trends_view"),
    path("trends/export/csv/", views.export_trends_csv, name="export_trends_csv"),
    path("analytics/users/export/csv/", views.export_users_summary_csv, name="export_users_summary_csv"),
    path("analytics/printers/export/csv/", views.export_printers_summary_csv, name="export_printers_summary_csv"),  # NEW
    path("jobs/export/csv/", views.export_jobs_csv, name="export_jobs_csv"),
    path("usage/export/datewise/csv/", views.export_datewise_usage_csv, name="export_datewise_usage_csv"),
    path("password-reset/", auth_views.PasswordResetView.as_view(), name="password_reset"),
    path("reports/usage/", views.usage_report_view, name="usage_report"),
    path("reports/user/", views.user_usage_report_view, name="user_usage_report"),
    path("ad-users/", views.ad_user_list, name="ad_user_list"),
    path("ad-users/create/", views.ad_user_create, name="ad_user_create"),
    path("ad-users/<int:pk>/update/", views.ad_user_update, name="ad_user_update"),
    path("ad-users/<int:pk>/delete/", views.ad_user_delete, name="ad_user_delete"),
    path("ad-users/upload/", views.ad_user_upload_excel, name="ad_user_upload_excel"),
    # path("printer/<str:printer_name>/incidents/refresh/", views.incident_refresh, name="incident_refresh"),
    # path("printer/<str:printer_name>/incidents/", views.incident_dashboard, name="incident_dashboard"),
    path("incidents/<str:printer_name>/", views.incident_dashboard, name="incident_dashboard"),
    path("incidents/<str:printer_name>/refresh/", views.incident_refresh, name="incident_refresh"),
    path("incidents/<str:printer_name>/pdf/", views.incident_report_pdf, name="incident_report_pdf"),  # NEW
]
