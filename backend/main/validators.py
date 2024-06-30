from django.utils.translation import gettext_lazy as _
from django.contrib.auth.validators import UnicodeUsernameValidator


class CustomUsernameValidator(UnicodeUsernameValidator):
    regex = r"^[\w.@+_]+$"
    message = _(
        "Enter a valid username. This value may contain only letters, "
        "numbers, and @/./+/_ characters."
    )

    def __call__(self, value):
        super().__call__(value)
