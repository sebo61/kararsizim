from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.core import mail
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


PASSWORD = "Gizli-parola-123"


def register_data(**overrides):
    data = {
        "username": "ayse",
        "email": "ayse@ornek.com",
        "password1": PASSWORD,
        "password2": PASSWORD,
    }
    data.update(overrides)
    return data


class RegisterTests(TestCase):
    def setUp(self):
        self.User = get_user_model()

    def test_valid_registration_logs_in_and_redirects(self):
        response = self.client.post("/kayit/", register_data(), follow=True)
        self.assertRedirects(response, "/")
        self.assertTrue(self.User.objects.filter(username="ayse").exists())
        self.assertTrue(response.context["user"].is_authenticated)
        self.assertContains(response, "Hoş geldin @ayse")

    def test_duplicate_email_rejected_case_insensitive(self):
        self.User.objects.create_user("mehmet", "ayse@ornek.com", PASSWORD)
        response = self.client.post("/kayit/", register_data(email="AYSE@Ornek.com"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu e-posta adresiyle zaten bir hesap var.")
        self.assertEqual(self.User.objects.count(), 1)

    def test_duplicate_username_rejected_case_insensitive(self):
        self.User.objects.create_user("Ali", "ali@ornek.com", PASSWORD)
        response = self.client.post("/kayit/", register_data(username="ali"))
        self.assertContains(response, "Bu kullanıcı adı zaten alınmış.")
        self.assertEqual(self.User.objects.count(), 1)

    def test_invalid_usernames_rejected(self):
        for bad in ["ab", "a" * 31, "ali veli", "ali-veli", "çağrı", "ali@x"]:
            with self.subTest(username=bad):
                response = self.client.post("/kayit/", register_data(username=bad))
                self.assertEqual(response.status_code, 200)
                self.assertFalse(self.User.objects.exists())

    def test_reserved_usernames_rejected(self):
        for reserved in ["admin", "Admin", "kararsizim", "destek"]:
            with self.subTest(username=reserved):
                response = self.client.post("/kayit/", register_data(username=reserved))
                self.assertContains(response, "Bu kullanıcı adı kullanılamaz.")
        self.assertFalse(self.User.objects.exists())

    def test_password_mismatch_and_weak_password_rejected(self):
        self.client.post("/kayit/", register_data(password2="Baska-parola-456"))
        self.client.post("/kayit/", register_data(password1="12345678", password2="12345678"))
        self.assertFalse(self.User.objects.exists())

    def test_email_stored_lowercase(self):
        self.client.post("/kayit/", register_data(email="Ayse@Ornek.COM"))
        self.assertEqual(self.User.objects.get().email, "ayse@ornek.com")

    def test_logged_in_user_redirected_from_register(self):
        user = self.User.objects.create_user("ayse", "ayse@ornek.com", PASSWORD)
        self.client.force_login(user)
        self.assertRedirects(self.client.get("/kayit/"), "/")


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("ayse", "ayse@ornek.com", PASSWORD)

    def test_login_with_email(self):
        response = self.client.post("/giris/", {"username": "ayse@ornek.com", "password": PASSWORD})
        self.assertRedirects(response, "/")
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_login_with_email_case_insensitive(self):
        response = self.client.post("/giris/", {"username": "AYSE@ornek.com", "password": PASSWORD})
        self.assertRedirects(response, "/")

    def test_login_with_username_not_allowed(self):
        response = self.client.post("/giris/", {"username": "ayse", "password": PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_wrong_password_shows_turkish_error(self):
        response = self.client.post("/giris/", {"username": "ayse@ornek.com", "password": "yanlis-parola"})
        self.assertContains(response, "E-posta veya parola hatalı.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_respects_next(self):
        response = self.client.post(
            "/giris/?next=/anket/yeni/",
            {"username": "ayse@ornek.com", "password": PASSWORD, "next": "/anket/yeni/"},
        )
        self.assertRedirects(response, "/anket/yeni/", fetch_redirect_response=False)

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/cikis/").status_code, 405)
        response = self.client.post("/cikis/")
        self.assertRedirects(response, "/")
        self.assertNotIn("_auth_user_id", self.client.session)


class EmailPrivacyTests(TestCase):
    def test_email_never_rendered_in_html(self):
        user = get_user_model().objects.create_user("ayse", "ayse@ornek.com", PASSWORD)
        self.client.force_login(user)
        from polls.models import Choice, Poll

        poll = Poll.objects.create(author=user, question="Hangisini seçsem?")
        Choice.objects.create(poll=poll, text="Bu", order=0)
        Choice.objects.create(poll=poll, text="Şu", order=1)
        urls = ["/", "/kayit/", "/giris/", "/anket/yeni/", f"/anket/{poll.pk}/",
                f"/anket/{poll.pk}/sil/", "/u/ayse/", "/olmayan-sayfa/",
                "/parola-sifirla/", "/parola-sifirla/gonderildi/", "/parola-sifirla/tamam/"]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url, follow=True)
                status = 404 if url == "/olmayan-sayfa/" else 200
                self.assertNotContains(response, "ayse@ornek.com", status_code=status)
                self.assertNotContains(response, "ornek.com", status_code=status)
        # Giriş yapmış kullanıcı adı üst barda görünür
        self.assertContains(self.client.get("/"), "@ayse")


class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("ayse", "ayse@ornek.com", PASSWORD)

    def request_reset(self, email):
        return self.client.post("/parola-sifirla/", {"email": email})

    def reset_link(self):
        body = mail.outbox[0].body
        return next(line for line in body.splitlines() if "/parola-sifirla/" in line).strip()

    def test_login_page_links_to_reset(self):
        self.assertContains(self.client.get("/giris/"), 'href="/parola-sifirla/"')

    def test_reset_email_sent_for_registered_email(self):
        response = self.request_reset("AYSE@ornek.com")
        self.assertRedirects(response, "/parola-sifirla/gonderildi/")
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["ayse@ornek.com"])
        self.assertIn("parolanı yenile", message.subject)
        self.assertIn("@ayse", message.body)
        self.assertTrue(self.reset_link().startswith("http://testserver/parola-sifirla/"))

    def test_unknown_email_looks_the_same_but_sends_nothing(self):
        response = self.request_reset("yok@ornek.com")
        self.assertRedirects(response, "/parola-sifirla/gonderildi/")
        self.assertEqual(len(mail.outbox), 0)

    def test_link_sets_new_password_and_is_single_use(self):
        self.request_reset("ayse@ornek.com")
        link = self.reset_link().replace("http://testserver", "")
        # Django jetonu oturuma taşıyıp "set-password" adresine yönlendirir
        response = self.client.get(link, follow=True)
        self.assertContains(response, "Yeni parola belirle")
        form_url = response.redirect_chain[-1][0]
        new_password = "Yepyeni-parola-456"
        response = self.client.post(form_url, {"new_password1": new_password, "new_password2": new_password})
        self.assertRedirects(response, "/parola-sifirla/tamam/")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new_password))
        # Aynı bağlantı ikinci kez kullanılamaz
        self.client.logout()
        self.assertContains(self.client.get(link, follow=True), "Bağlantı geçersiz")

    def test_weak_new_password_rejected_in_turkish(self):
        self.request_reset("ayse@ornek.com")
        link = self.reset_link().replace("http://testserver", "")
        form_url = self.client.get(link, follow=True).redirect_chain[-1][0]
        response = self.client.post(form_url, {"new_password1": "12345678", "new_password2": "12345678"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Yeni parola (tekrar)")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_tampered_link_is_invalid(self):
        response = self.client.get("/parola-sifirla/MQ/yanlis-jeton/")
        self.assertContains(response, "Bağlantı geçersiz")
