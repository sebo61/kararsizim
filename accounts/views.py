from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import RegisterForm


def register(request):
    if request.user.is_authenticated:
        return redirect("poll_list")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Birden fazla backend olduğu için hangisiyle giriş yapıldığı belirtilmeli
            login(request, user, backend="accounts.backends.EmailBackend")
            messages.success(request, f"Hoş geldin @{user.username}!")
            return redirect("poll_list")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})
