"""Forms for user management (Admin only)."""
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User

INPUT_CLASS = "mt-1 w-full rounded-xl border border-stone-300 bg-stone-50/50 px-3 py-2 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20"


class UserCreateForm(UserCreationForm):
    """Create a new user with role."""
    email = forms.EmailField(required=False)
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "role", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].choices = User.Role.choices
        for name, field in self.fields.items():
            if hasattr(field.widget, "attrs"):
                field.widget.attrs.setdefault("class", INPUT_CLASS)
            if isinstance(field.widget, (forms.PasswordInput,)):
                field.widget.attrs.setdefault("class", INPUT_CLASS)


class UserEditForm(forms.ModelForm):
    """Edit user role and profile (Admin only)."""
    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "role", "is_active")
        widgets = {"username": forms.TextInput(attrs={"readonly": True, "class": INPUT_CLASS})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].choices = User.Role.choices
        self.fields["username"].disabled = True
        for name, field in self.fields.items():
            if hasattr(field.widget, "attrs") and "class" not in field.widget.attrs:
                field.widget.attrs["class"] = INPUT_CLASS
        self.fields["username"].widget.attrs["class"] = INPUT_CLASS


class UserSetPasswordForm(forms.Form):
    """Set password for a user (Admin only)."""
    new_password1 = forms.CharField(label="New password", widget=forms.PasswordInput(attrs={"class": INPUT_CLASS}), strip=False)
    new_password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput(attrs={"class": INPUT_CLASS}), strip=False)

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_new_password2(self):
        password1 = self.cleaned_data.get("new_password1")
        password2 = self.cleaned_data.get("new_password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords don't match.")
        return password2

    def save(self, commit=True):
        self.user.set_password(self.cleaned_data["new_password1"])
        if commit:
            self.user.save()
        return self.user
