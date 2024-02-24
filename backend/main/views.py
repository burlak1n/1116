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
def page1(request):
    """
    Render account/page1.html with user data.

    Requires the user to be authenticated. Redirects to the login page if the user is not authenticated.

    **Template:**

    :template:`account/page1.html`

    :param HttpRequest request: The HTTP request object.
    :return: Rendered page1.html with user data.
    :rtype: HttpResponse
    """
    context = {
        "user": request.user,
    }
    return render(request, "account/page1.html", context)


@login_required
def page2(request):
    """
    Render account/page2.html with user data.

    Requires the user to be authenticated. Redirects to the login page if the user is not authenticated.

    **Template:**

    :template:`account/page2.html`

    :param HttpRequest request: The HTTP request object.
    :return: Rendered page2.html with user data.
    :rtype: HttpResponse
    """
    context = {
        "user": request.user,
    }
    return render(request, "account/page2.html", context)


@login_required
def page3(request):
    """
    Render account/page3.html with user data.

    Requires the user to be authenticated. Redirects to the login page if the user is not authenticated.

    **Template:**

    :template:`account/page3.html`

    :param HttpRequest request: The HTTP request object.
    :return: Rendered page3.html with user data.
    :rtype: HttpResponse
    """
    context = {
        "user": request.user,
    }
    return render(request, "account/page3.html", context)

