from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import EmailLoginForm, NewPasswordForm, PasswordResetRequestForm

urlpatterns = [
    path("kayit/", views.register, name="register"),
    path(
        "giris/",
        auth_views.LoginView.as_view(
            template_name="accounts/login.html",
            authentication_form=EmailLoginForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    # Django 5'te LogoutView yalnızca POST kabul eder
    path("cikis/", auth_views.LogoutView.as_view(), name="logout"),
    # Parola sıfırlama: Django'nun hazır view'ları, Türkçe şablon ve formlarla
    path(
        "parola-sifirla/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset_form.html",
            form_class=PasswordResetRequestForm,
            email_template_name="accounts/password_reset_email.txt",
            subject_template_name="accounts/password_reset_subject.txt",
        ),
        name="password_reset",
    ),
    path(
        "parola-sifirla/gonderildi/",
        auth_views.PasswordResetDoneView.as_view(template_name="accounts/password_reset_done.html"),
        name="password_reset_done",
    ),
    path(
        "parola-sifirla/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="accounts/password_reset_confirm.html",
            form_class=NewPasswordForm,
        ),
        name="password_reset_confirm",
    ),
    path(
        "parola-sifirla/tamam/",
        auth_views.PasswordResetCompleteView.as_view(template_name="accounts/password_reset_complete.html"),
        name="password_reset_complete",
    ),
]
