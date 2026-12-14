from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import RESERVED_USERNAMES

User = get_user_model()


class RegisterForm(UserCreationForm):
    """Kayıt: kullanıcı adı, e-posta, parola, parola tekrar."""

    class Meta:
        model = User
        fields = ("username", "email")
        labels = {"username": "Kullanıcı adı", "email": "E-posta"}
        help_texts = {
            "username": "3–30 karakter: harf, rakam, alt çizgi (_) ve nokta (.). Anketlerinde bu ad görünür.",
            "email": "Yalnızca giriş için kullanılır, kimseye gösterilmez.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        self.fields["password1"].label = "Parola"
        self.fields["password1"].help_text = "En az 8 karakter; çok yaygın ya da yalnızca rakamlardan oluşan parolalar kabul edilmez."
        self.fields["password2"].label = "Parola (tekrar)"
        self.fields["password2"].help_text = ""
        self.fields["username"].widget.attrs.update({"autocomplete": "username", "autofocus": True})
        self.fields["email"].widget.attrs.update({"autocomplete": "email"})

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if username.lower() in RESERVED_USERNAMES:
            raise forms.ValidationError("Bu kullanıcı adı kullanılamaz.")
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Bu kullanıcı adı zaten alınmış.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Bu e-posta adresiyle zaten bir hesap var.")
        return email


class EmailLoginForm(AuthenticationForm):
    """Django'nun giriş formu; "username" alanı e-posta olarak kullanılır."""

    username = forms.EmailField(
        label="E-posta",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}),
    )

    error_messages = {
        "invalid_login": "E-posta veya parola hatalı.",
        "inactive": "Bu hesap devre dışı.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password"].label = "Parola"
