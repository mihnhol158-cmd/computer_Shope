from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import Order


def style_form(form):
    """Give every non-radio widget the shared dark-theme input class."""
    for f in form.fields.values():
        if not isinstance(f.widget, forms.RadioSelect):
            f.widget.attrs["class"] = (f.widget.attrs.get("class", "") + " field").strip()


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["full_name", "email", "phone", "address", "payment_method"]
        labels = {
            "full_name": "ឈ្មោះពេញ (Full Name)",
            "email": "អ៊ីមែល (Email)",
            "phone": "លេខទូរស័ព្ទ (Phone)",
            "address": "អាសយដ្ឋានដឹកជញ្ជូន (Address)",
            "payment_method": "វិធីទូទាត់ (Payment Method)",
        }
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3}),
            "payment_method": forms.RadioSelect,
        }

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        style_form(self)


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        style_form(self)


class StyledRegisterForm(UserCreationForm):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        style_form(self)
