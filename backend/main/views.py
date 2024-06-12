from django.shortcuts import render
from django.contrib.auth.decorators import login_required


def home(request):
    """
    This is the home page view.
    """
    return render(request, "home.html")


@login_required
def user_profile(request):
    """
    Display user profile information.

    Requires the user to be authenticated. Redirects to login page if the user is not authenticated.

    **Template:**

    :template:`account/profile.html`
    """
    return render(request, "account/profile.html", {"user": request.user})


@login_required
def experiment_planning_1(request):
    context = {
        "user": request.user,
    }
    return render(request, "experiment_planning/1.html", context)


@login_required
def experiment_planning_2(request):
    context = {
        "user": request.user,
    }
    return render(request, "experiment_planning/2.html", context)


@login_required
def experiment_planning_3(request):
    context = {
        "user": request.user,
    }
    return render(request, "experiment_planning/3.html", context)


@login_required
def experiment_planning_4(request):
    context = {
        "user": request.user,
    }
    return render(request, "experiment_planning/4.html", context)


@login_required
def experiment_planning_5(request):
    context = {
        "user": request.user,
    }
    return render(request, "experiment_planning/5.html", context)

@login_required
def experiment_planning_6(request):
    context = {
        "user": request.user,
    }
    return render(request, "experiment_planning/6.html", context)

@login_required
def experiment_planning_7(request):
    context = {
        "user": request.user,
    }
    return render(request, "experiment_planning/7.html", context)

@login_required
def experiment_planning_8(request):
    context = {
        "user": request.user,
    }
    return render(request, "experiment_planning/8.html", context)
