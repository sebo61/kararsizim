from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailBackend(ModelBackend):
    """E-posta (büyük/küçük harf duyarsız) + parola ile giriş."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        # AuthenticationForm alanı "username" adıyla gönderir; burada içeriği e-postadır.
        email = kwargs.get("email") or username
        if not email or password is None or "@" not in email:
            return None
        User = get_user_model()
        try:
            user = User.objects.get(email__iexact=email.strip())
        except User.DoesNotExist:
            # Zamanlama farkıyla hesap varlığı anlaşılmasın diye parola hash'i yine çalıştırılır
            User().set_password(password)
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
