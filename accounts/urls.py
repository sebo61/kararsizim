from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import EmailLoginForm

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
]
