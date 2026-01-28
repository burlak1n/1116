from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from main import views as main_views
from main.views import logout_view, user_results_ajax

handler403 = "main.views.error_403"
handler404 = "main.views.error_404"
urlpatterns = [
    path("", main_views.main, name="main"),
    path(
        "admin/get-correct-values/",
        main_views.get_correct_values,
        name="get_correct_values",
    ),
    path("admin/", admin.site.urls),
    path("api/ollama/", main_views.request_to_ollama, name="request_to_ollama"),
    path("accounts/", include("allauth.urls")),
    path("accounts/logout/", logout_view, name="logout"),
    path("accounts/profile/", main_views.user_profile, name="profile"),
    path(
        "accounts/profile/manage-exam/",
        main_views.manage_exam,
        name="manage_exam",
    ),
    path("accounts/profile/ajax/", user_results_ajax, name="user_results_ajax"),
    path(
        "accounts/profile/statistics/",
        main_views.user_profile_stats,
        name="profile_stats",
    ),
    path(
        "experiment-planning/activity/",
        main_views.experiment_planning_users_activity,
        name="experiment_planning_users_activity",
    ),
    path(
        "experiment-planning/start/",
        main_views.start_experiment_planning,
        name="start_experiment_planning",
    ),
    path(
        "experiment-planning/feedback/",
        main_views.experiment_planning_feedback,
        name="experiment_planning_feedback",
    ),
    path(
        "experiment-planning/1",
        main_views.experiment_planning_1,
        name="experiment_planning_1",
    ),
    path(
        "experiment-planning/2",
        main_views.experiment_planning_2,
        name="experiment_planning_2",
    ),
    path(
        "experiment-planning/3",
        main_views.experiment_planning_3,
        name="experiment_planning_3",
    ),
    path(
        "experiment-planning/4/1",
        main_views.experiment_planning_4_1,
        name="experiment_planning_4_1",
    ),
    path(
        "experiment-planning/4/2",
        main_views.experiment_planning_4_2,
        name="experiment_planning_4_2",
    ),
    path(
        "experiment-planning/5",
        main_views.experiment_planning_5,
        name="experiment_planning_5",
    ),
    path(
        "experiment-planning/6",
        main_views.experiment_planning_6,
        name="experiment_planning_6",
    ),
    path(
        "experiment-planning/7",
        main_views.experiment_planning_7,
        name="experiment_planning_7",
    ),
    path(
        "experiment-planning/8",
        main_views.experiment_planning_8,
        name="experiment_planning_8",
    ),
    path(
        "experiment-planning/9",
        main_views.experiment_planning_9,
        name="experiment_planning_9",
    ),
    path(
        "experiment-planning/10",
        main_views.experiment_planning_10,
        name="experiment_planning_10",
    ),
    path(
        "experiment-planning/11",
        main_views.experiment_planning_11,
        name="experiment_planning_11",
    ),
    path(
        "experiment-planning/12",
        main_views.experiment_planning_12,
        name="experiment_planning_12",
    ),
    path(
        "experiment-planning/13",
        main_views.experiment_planning_13,
        name="experiment_planning_13",
    ),
    path(
        "experiment-planning/14",
        main_views.experiment_planning_14,
        name="experiment_planning_14",
    ),
    path(
        "experiment-planning/15",
        main_views.experiment_planning_15,
        name="experiment_planning_15",
    ),
    path(
        "experiment-planning/16",
        main_views.experiment_planning_16,
        name="experiment_planning_16",
    ),
    path(
        "experiment-planning/17",
        main_views.experiment_planning_17,
        name="experiment_planning_17",
    ),
    path(
        "experiment-planning/completed/",
        main_views.experiment_planning_completed,
        name="experiment_planning_completed",
    ),
    # Analytics endpoints
    path("api/analytics/log/", main_views.log_analytics_event, name="log_analytics"),
    path("analytics/dashboard/", main_views.analytics_dashboard, name="analytics_dashboard"),
    path("analytics/export/csv/", main_views.export_analytics_csv, name="analytics_export_csv"),
    path("analytics/export/excel/", main_views.export_analytics_excel, name="analytics_export_excel"),
    path("api/analytics/stats/", main_views.analytics_api_stats, name="analytics_api_stats"),
    path("api/analytics/errors/", main_views.analytics_api_errors, name="analytics_api_errors"),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0]
    )
