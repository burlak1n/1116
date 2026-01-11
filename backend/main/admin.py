"""
Django Admin configuration for main app models.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe

from main.models import (
    CustomUser,
    ExperimentPlannings,
    Factors,
    Exams,
    UserActions,
    UserInteractionLog,
    UserAnalyticsSummary,
)


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ["username", "first_name", "study_group", "is_staff", "date_joined"]
    list_filter = ["is_staff", "study_group", "date_joined"]
    search_fields = ["username", "first_name", "study_group"]
    readonly_fields = ["date_joined", "last_login"]
    
    fieldsets = (
        ("Основная информация", {
            "fields": ("username", "first_name", "study_group")
        }),
        ("Права доступа", {
            "fields": ("is_active", "is_staff", "is_superuser")
        }),
        ("Даты", {
            "fields": ("date_joined", "last_login")
        }),
    )


@admin.register(ExperimentPlannings)
class ExperimentPlanningsAdmin(admin.ModelAdmin):
    list_display = ["id", "m", "alpha", "dof"]
    list_filter = ["m", "alpha"]
    search_fields = ["id"]


class FactorsInline(admin.TabularInline):
    model = Factors
    extra = 0


@admin.register(Factors)
class FactorsAdmin(admin.ModelAdmin):
    list_display = ["id", "experiment_planning", "factor_name", "factor_value", "delta_name", "delta_value"]
    list_filter = ["experiment_planning"]
    search_fields = ["factor_name", "delta_name"]


@admin.register(Exams)
class ExamsAdmin(admin.ModelAdmin):
    list_display = ["id", "comment", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["comment"]
    list_editable = ["is_active"]


@admin.register(UserActions)
class UserActionsAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "user_link",
        "attempt_num",
        "completed_step_num",
        "completed_step_at",
        "score",
        "mistakes",
        "duration_display",
    ]
    list_filter = [
        "regression_analysis_type",
        "completed_step_at",
        "exam",
    ]
    search_fields = ["user__username", "user__first_name"]
    readonly_fields = ["completed_step_at", "ip_address", "user_agent"]
    date_hierarchy = "completed_step_at"
    
    def user_link(self, obj):
        url = reverse("admin:main_customuser_change", args=[obj.user.id])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    user_link.short_description = "User"
    
    def duration_display(self, obj):
        if obj.duration:
            minutes = obj.duration // 60
            seconds = obj.duration % 60
            return f"{minutes}m {seconds}s"
        return "-"
    duration_display.short_description = "Duration"


@admin.register(UserInteractionLog)
class UserInteractionLogAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "user_link",
        "event_type",
        "page",
        "element_id",
        "timestamp",
        "duration_display",
    ]
    list_filter = [
        "event_type",
        "timestamp",
        "page",
    ]
    search_fields = [
        "user__username",
        "user__first_name",
        "page",
        "element_id",
    ]
    readonly_fields = ["id", "timestamp", "event_data_display"]
    date_hierarchy = "timestamp"
    ordering = ["-timestamp"]
    
    def user_link(self, obj):
        url = reverse("admin:main_customuser_change", args=[obj.user.id])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    user_link.short_description = "User"
    
    def duration_display(self, obj):
        if obj.duration:
            return f"{obj.duration}ms"
        return "-"
    duration_display.short_description = "Duration"
    
    def event_data_display(self, obj):
        if obj.event_data:
            import json
            formatted = json.dumps(obj.event_data, indent=2, ensure_ascii=False)
            return format_html("<pre>{}</pre>", formatted)
        return "-"
    event_data_display.short_description = "Event Data"


@admin.register(UserAnalyticsSummary)
class UserAnalyticsSummaryAdmin(admin.ModelAdmin):
    list_display = [
        "user_link",
        "date",
        "total_sessions",
        "total_interactions",
        "completed_steps",
        "average_step_duration",
        "errors_count",
    ]
    list_filter = [
        "date",
    ]
    search_fields = [
        "user__username",
        "user__first_name",
    ]
    readonly_fields = ["date"]
    date_hierarchy = "date"
    ordering = ["-date"]
    
    def user_link(self, obj):
        url = reverse("admin:main_customuser_change", args=[obj.user.id])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    user_link.short_description = "User"


# Custom admin site configuration
admin.site.site_header = "Планирование эксперимента - Админ панель"
admin.site.site_title = "Админ панель"
admin.site.index_title = "Управление системой"
