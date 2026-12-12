from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase


class UserModelTests(TestCase):
    def test_custom_user_model(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "accounts.User")
        self.assertEqual(get_user_model()._meta.label, "accounts.User")

    def test_email_saved_lowercase(self):
        user = get_user_model().objects.create_user("ali", "Ali@Ornek.COM", "Gizli-parola-123")
        self.assertEqual(user.email, "ali@ornek.com")

    def test_username_case_insensitive_unique(self):
        User = get_user_model()
        User.objects.create_user("Ali", "a@ornek.com", "Gizli-parola-123")
        with self.assertRaises(IntegrityError):
            User.objects.create_user("ali", "b@ornek.com", "Gizli-parola-123")

    def test_superuser_can_open_admin(self):
        get_user_model().objects.create_superuser("yonetici", "y@ornek.com", "Gizli-parola-123")
        self.client.login(username="yonetici", password="Gizli-parola-123")
        self.assertEqual(self.client.get("/admin/").status_code, 200)
