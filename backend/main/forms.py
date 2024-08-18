from django import forms
from allauth.account.forms import SignupForm


class CustomSignupForm(SignupForm):
    first_name = forms.CharField(max_length=50, required=True)
    study_group = forms.CharField(max_length=10, required=True)

    def save(self, request):
        user = super(CustomSignupForm, self).save(request)
        user.first_name = self.cleaned_data["first_name"]
        user.study_group = self.cleaned_data["study_group"]
        user.save()
        return user
