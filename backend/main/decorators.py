from django.shortcuts import redirect
from functools import wraps


def check_variant_number(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        variant_number = request.session.get("variant_number")
        if not variant_number:
            return redirect("profile")
        return view_func(request, *args, **kwargs)
    return _wrapped_view
