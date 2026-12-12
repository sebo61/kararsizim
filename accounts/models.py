from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower

username_validator = RegexValidator(
    regex=r"^[a-zA-Z0-9_.]{3,30}$",
    message="Kullanıcı adı 3–30 karakter olmalı; yalnızca harf, rakam, alt çizgi (_) ve nokta (.) içerebilir.",
)

# Kayıt formunda (Faz 1) reddedilecek kullanıcı adları
RESERVED_USERNAMES = frozenset(
    {"admin", "root", "kararsizim", "destek", "support", "moderator", "null", "undefined"}
)


class User(AbstractUser):
    username = models.CharField(
        "kullanıcı adı",
        max_length=30,
        unique=True,
        validators=[username_validator],
        error_messages={"unique": "Bu kullanıcı adı zaten alınmış."},
    )
    email = models.EmailField(
        "e-posta",
        unique=True,
        error_messages={"unique": "Bu e-posta adresiyle zaten bir hesap var."},
    )

    REQUIRED_FIELDS = ["email"]

    class Meta:
        verbose_name = "kullanıcı"
        verbose_name_plural = "kullanıcılar"
        constraints = [
            # "Ali" ve "ali" aynı kullanıcı adı sayılır
            models.UniqueConstraint(Lower("username"), name="username_ci_unique"),
        ]

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        super().save(*args, **kwargs)
