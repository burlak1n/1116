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
