from django import forms

from .models import PrintServer

class UsageReportForm(forms.Form):
    server = forms.ModelChoiceField(
        queryset=PrintServer.objects.filter(enabled=True),
        required=False,
        empty_label="All Servers",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )
    top_n = forms.IntegerField(
        min_value=1,
        max_value=100,
        initial=10,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )

class UserUsageReportForm(forms.Form):
    server = forms.ModelChoiceField(
        queryset=PrintServer.objects.filter(enabled=True),
        required=False,
        empty_label="All Servers",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    user = forms.ChoiceField(
        choices=[],
        widget=forms.Select(attrs={"class": "form-select"})
    )
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )

    def __init__(self, *args, user_choices=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user_choices:
            self.fields["user"].choices = user_choices



# from django import forms




from django import forms
from .models import ADUser

class ADUserForm(forms.ModelForm):
    class Meta:
        model = ADUser
        fields = ["name", "user"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Full Name"}),
            "user": forms.TextInput(attrs={"class": "form-control", "placeholder": "AD Username (e.g. arijitm4434)"}),
        }

class UploadExcelForm(forms.Form):
    file = forms.FileField(widget=forms.ClearableFileInput(attrs={"class": "form-control"}))
