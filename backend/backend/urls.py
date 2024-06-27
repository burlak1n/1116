"""backend URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from django.views.generic.base import RedirectView

from main import views as main_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("home/", main_views.home, name="home"),
    path("", RedirectView.as_view(url="/accounts/signup", permanent=True)),
    path("accounts/profile/", main_views.user_profile, name="profile"),
    path("accounts/", include("allauth.urls")),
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
        "experiment-planning/1/",
        main_views.experiment_planning_1,
        name="experiment_planning_1",
    ),
    path(
        "experiment-planning/2/",
        main_views.experiment_planning_2,
        name="experiment_planning_2",
    ),
    path(
        "experiment-planning/3/",
        main_views.experiment_planning_3,
        name="experiment_planning_3",
    ),
    path(
        "experiment-planning/4/",
        main_views.experiment_planning_4,
        name="experiment_planning_4",
    ),
    path(
        "experiment-planning/5/",
        main_views.experiment_planning_5,
        name="experiment_planning_5",
    ),
    path(
        "experiment-planning/6/",
        main_views.experiment_planning_6,
        name="experiment_planning_6",
    ),
    path(
        "experiment-planning/7/",
        main_views.experiment_planning_7,
        name="experiment_planning_7",
    ),
    path(
        "experiment-planning/8/",
        main_views.experiment_planning_8,
        name="experiment_planning_8",
    ),
    path(
        "experiment-planning/9/",
        main_views.experiment_planning_9,
        name="experiment_planning_9",
    ),
    path(
        "experiment-planning/10/",
        main_views.experiment_planning_10,
        name="experiment_planning_10",
    ),
    path(
        "experiment-planning/11/",
        main_views.experiment_planning_11,
        name="experiment_planning_11",
    ),
    path(
        "experiment-planning/12/",
        main_views.experiment_planning_12,
        name="experiment_planning_12",
    ),
    path(
        "experiment-planning/13/",
        main_views.experiment_planning_13,
        name="experiment_planning_13",
    ),
    path(
        "experiment-planning/14/",
        main_views.experiment_planning_14,
        name="experiment_planning_14",
    ),
    path(
        "experiment-planning/15/",
        main_views.experiment_planning_15,
        name="experiment_planning_15",
    ),
    path(
        "experiment-planning/16/",
        main_views.experiment_planning_16,
        name="experiment_planning_16",
    ),
    path(
        "experiment-planning/17/",
        main_views.experiment_planning_17,
        name="experiment_planning_17",
    ),
    path(
        "experiment-planning/completed/",
        main_views.experiment_planning_completed,
        name="experiment_planning_completed",
    ),
]
