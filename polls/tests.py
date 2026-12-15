from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Choice, Poll

PASSWORD = "Gizli-Parola-123"


class SkeletonTests(TestCase):
    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kararsızım çalışıyor")


class PollCreateTests(TestCase):
    url = "/anket/yeni/"

    def setUp(self):
        self.user = get_user_model().objects.create_user("ayse", "ayse@ornek.com", PASSWORD)
        self.client.force_login(self.user)

    def post(self, choices, question="Bu akşam ne yapsam?", description=""):
        return self.client.post(
            self.url,
            {"question": question, "description": description, "choices": choices},
        )

    def test_anonymous_redirected_to_login(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(response, "/giris/?next=/anket/yeni/")
        response = self.client.post(self.url, {"question": "Soru soru", "choices": ["a", "b"]})
        self.assertRedirects(response, "/giris/?next=/anket/yeni/")
        self.assertFalse(Poll.objects.exists())

    def test_form_renders_five_choice_inputs(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="choices"', count=5)
        self.assertContains(response, "create-poll.js")

    def test_valid_poll_created(self):
        response = self.post(["Sinema", "", " Yürüyüş ", "", "Evde dizi"], description="Hava güzel.")
        poll = Poll.objects.get()
        self.assertRedirects(response, reverse("poll_detail", args=[poll.pk]))
        self.assertEqual(poll.author, self.user)
        self.assertEqual(poll.question, "Bu akşam ne yapsam?")
        self.assertEqual(poll.description, "Hava güzel.")
        self.assertTrue(poll.is_active)
        self.assertEqual(
            list(poll.choices.values_list("text", "order")),
            [("Sinema", 0), ("Yürüyüş", 1), ("Evde dizi", 2)],
        )

    def test_detail_shows_poll(self):
        self.post(["Sinema", "Yürüyüş"])
        response = self.client.get(reverse("poll_detail", args=[Poll.objects.get().pk]))
        self.assertContains(response, "Bu akşam ne yapsam?")
        self.assertContains(response, "Sinema")
        self.assertContains(response, "@ayse")
        self.assertContains(response, "Anketin yayında!")

    def test_one_choice_rejected(self):
        response = self.post(["Sinema", "", "", "", ""])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "En az 2 seçenek gir.")
        self.assertFalse(Poll.objects.exists())

    def test_six_choices_rejected(self):
        response = self.post(["a", "b", "c", "d", "e", "f"])
        self.assertContains(response, "En fazla 5 seçenek girebilirsin.")
        self.assertFalse(Poll.objects.exists())

    def test_duplicate_choice_rejected_case_insensitive(self):
        response = self.post(["Sinema", "SİNEMA ", "sinema"])
        self.assertContains(response, "birden fazla kez yazılmış")
        self.assertFalse(Poll.objects.exists())

    def test_duplicate_choice_rejected_turkish_dotted_i(self):
        response = self.post(["SİNEMA", "sinema"])
        self.assertContains(response, "birden fazla kez yazılmış")
        self.assertFalse(Poll.objects.exists())

    def test_too_long_choice_rejected(self):
        response = self.post(["a" * 81, "b"])
        self.assertContains(response, "en fazla 80 karakter")
        self.assertFalse(Poll.objects.exists())

    def test_short_question_rejected(self):
        response = self.post(["a", "b"], question="  Ne ")
        self.assertContains(response, "Soru en az 5 karakter olmalı.")
        self.assertFalse(Poll.objects.exists())

    def test_empty_question_rejected(self):
        response = self.post(["a", "b"], question="   ")
        self.assertContains(response, "Bu alan zorunludur.")
        self.assertFalse(Poll.objects.exists())

    def test_entered_values_kept_after_error(self):
        response = self.post(["Sinema", "", "", "", ""], question="Ne izlesem acaba?")
        self.assertContains(response, 'value="Sinema"')
        self.assertContains(response, 'value="Ne izlesem acaba?"')
        self.assertContains(response, 'name="choices"', count=5)

    def test_choice_values_escaped(self):
        self.post(["<script>alert(1)</script>", "b"])
        response = self.client.get(reverse("poll_detail", args=[Poll.objects.get().pk]))
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;")


class PollDetailTests(TestCase):
    def test_inactive_poll_returns_404(self):
        user = get_user_model().objects.create_user("ali", "ali@ornek.com", PASSWORD)
        poll = Poll.objects.create(author=user, question="Gizli anket mi?", is_active=False)
        Choice.objects.create(poll=poll, text="Evet", order=0)
        response = self.client.get(reverse("poll_detail", args=[poll.pk]))
        self.assertEqual(response.status_code, 404)

    def test_missing_poll_returns_404(self):
        self.assertEqual(self.client.get("/anket/999/").status_code, 404)
