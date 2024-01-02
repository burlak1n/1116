from django.shortcuts import render


def home(request):
    """
    This is the home page view.
    """
    return render(request, "home.html")
