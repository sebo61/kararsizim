import hashlib

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Choice, Poll, Vote
from .utils import VOTER_COOKIE, poll_results

PASSWORD = "Gizli-Parola-123"


def make_poll(author, question="Bu akşam ne yapsam?", choices=("Sinema", "Yürüyüş"), **kwargs):
    poll = Poll.objects.create(author=author, question=question, **kwargs)
    for index, text in enumerate(choices):
        Choice.objects.create(poll=poll, text=text, order=index)
    return poll


class HomeEmptyStateTests(TestCase):
    def test_empty_state(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Henüz anket yok.")
        self.assertContains(response, "İlk kararsızlığı sen paylaş!")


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


class VoteTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user("ayse", "ayse@ornek.com", PASSWORD)
        self.member = User.objects.create_user("mehmet", "mehmet@ornek.com", PASSWORD)
        self.poll = make_poll(self.owner)
        self.sinema, self.yuruyus = self.poll.choices.all()
        self.vote_url = reverse("vote", args=[self.poll.pk])
        self.detail_url = reverse("poll_detail", args=[self.poll.pk])

    def vote(self, choice, json=False):
        headers = {"Accept": "application/json"} if json else {}
        return self.client.post(self.vote_url, {"choice": choice.pk}, headers=headers)

    def test_anonymous_vote_sets_signed_cookie_and_stores_hash(self):
        response = self.vote(self.sinema)
        self.assertRedirects(response, self.detail_url)
        cookie = response.cookies[VOTER_COOKIE]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        vote = Vote.objects.get()
        self.assertIsNone(vote.user)
        self.assertEqual(vote.choice, self.sinema)
        # Çerezin kendisi değil, UUID'nin SHA-256 hash'i saklanır.
        self.assertNotIn(vote.voter_token, cookie.value)
        uuid_part = cookie.value.split(":")[0]
        self.assertEqual(vote.voter_token, hashlib.sha256(uuid_part.encode()).hexdigest())

    def test_anonymous_second_vote_with_same_cookie_rejected(self):
        self.vote(self.sinema)
        response = self.vote(self.yuruyus, json=True)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {"ok": False, "error": "Bu ankete zaten oy verdiniz."})
        self.assertEqual(Vote.objects.count(), 1)

    def test_anonymous_second_vote_without_js_shows_message(self):
        self.vote(self.sinema)
        response = self.client.post(self.vote_url, {"choice": self.yuruyus.pk}, follow=True)
        self.assertRedirects(response, self.detail_url)
        self.assertContains(response, "Bu ankete zaten oy verdiniz.")
        self.assertEqual(Vote.objects.count(), 1)

    def test_tampered_cookie_treated_as_new_voter(self):
        self.client.cookies[VOTER_COOKIE] = "sahte-deger"
        response = self.vote(self.sinema)
        self.assertEqual(response.status_code, 302)
        self.assertIn(VOTER_COOKIE, response.cookies)
        self.assertNotEqual(response.cookies[VOTER_COOKIE].value, "sahte-deger")

    def test_member_vote_and_second_vote_rejected(self):
        self.client.force_login(self.member)
        response = self.vote(self.sinema, json=True)
        self.assertEqual(response.status_code, 200)
        vote = Vote.objects.get()
        self.assertEqual(vote.user, self.member)
        self.assertIsNone(vote.voter_token)
        self.assertNotIn(VOTER_COOKIE, response.cookies)
        response = self.vote(self.yuruyus, json=True)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Vote.objects.count(), 1)

    def test_json_response_format(self):
        response = self.vote(self.sinema, json=True)
        self.assertEqual(
            response.json(),
            {
                "ok": True,
                "total": 1,
                "voted_choice_id": self.sinema.pk,
                "results": [
                    {"id": self.sinema.pk, "text": "Sinema", "votes": 1, "percent": 100.0},
                    {"id": self.yuruyus.pk, "text": "Yürüyüş", "votes": 0, "percent": 0.0},
                ],
            },
        )

    def test_choice_from_other_poll_rejected(self):
        other = make_poll(self.owner, question="Başka bir anket", choices=("A", "B"))
        response = self.client.post(
            self.vote_url, {"choice": other.choices.first().pk}, headers={"Accept": "application/json"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "Geçersiz seçenek.")
        self.assertFalse(Vote.objects.exists())

    def test_missing_or_invalid_choice_rejected(self):
        for value in ["", "abc", "999999"]:
            with self.subTest(value=value):
                response = self.client.post(
                    self.vote_url, {"choice": value}, headers={"Accept": "application/json"}
                )
                self.assertEqual(response.status_code, 400)
        self.assertFalse(Vote.objects.exists())

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(self.vote_url).status_code, 405)

    def test_inactive_poll_cannot_be_voted(self):
        self.poll.is_active = False
        self.poll.save()
        self.assertEqual(self.vote(self.sinema).status_code, 404)
        self.assertFalse(Vote.objects.exists())

    def test_vote_requires_csrf_token(self):
        from django.test import Client

        client = Client(enforce_csrf_checks=True)
        response = client.post(self.vote_url, {"choice": self.sinema.pk})
        self.assertEqual(response.status_code, 403)

    def test_registered_after_anonymous_vote_can_vote_again(self):
        # Doküman 4.5 madde 6: çerez oyu hesaba bağlanmaz.
        self.vote(self.sinema)
        self.client.force_login(self.member)
        self.assertEqual(self.vote(self.yuruyus, json=True).status_code, 200)
        self.assertEqual(Vote.objects.count(), 2)

    def test_deleting_member_keeps_votes_anonymously(self):
        self.client.force_login(self.member)
        self.vote(self.sinema)
        own = make_poll(self.member, question="Mehmet'in anketi", choices=("X", "Y"))
        Vote.objects.create(poll=own, choice=own.choices.first(), user=self.member)
        self.member.delete()
        vote = Vote.objects.get()  # kendi anketi ve oyu silindi, diğer oy kaldı
        self.assertEqual(vote.poll, self.poll)
        self.assertIsNone(vote.user)
        self.assertEqual(len(vote.voter_token), 64)


class PollDetailVisibilityTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user("ayse", "ayse@ornek.com", PASSWORD)
        self.member = User.objects.create_user("mehmet", "mehmet@ornek.com", PASSWORD)
        self.poll = make_poll(self.owner)
        self.sinema = self.poll.choices.first()
        self.url = reverse("poll_detail", args=[self.poll.pk])
        Vote.objects.create(poll=self.poll, choice=self.sinema, voter_token="a" * 64)

    def test_visitor_sees_buttons_and_total_only(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'name="choice"', count=2)
        self.assertContains(response, "Sonuçlar oy verince görünür.")
        self.assertNotContains(response, 'class="results"')
        self.assertContains(response, "vote.js")

    def test_after_vote_sees_results_without_buttons(self):
        self.client.post(reverse("vote", args=[self.poll.pk]), {"choice": self.sinema.pk})
        response = self.client.get(self.url)
        self.assertContains(response, 'class="results"')
        self.assertContains(response, "✓ Senin seçimin")
        self.assertContains(response, "%100 · 2 oy")
        self.assertNotContains(response, 'name="choice"')
        self.assertNotContains(response, "vote.js")

    def test_owner_without_vote_sees_results_and_buttons(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.url)
        self.assertContains(response, 'class="results"')
        self.assertContains(response, 'name="choice"', count=2)
        self.assertContains(response, "Sen de oy ver:")
        self.assertContains(response, "Anketi sil")

    def test_owner_after_vote_sees_only_results(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("vote", args=[self.poll.pk]), {"choice": self.sinema.pk})
        response = self.client.get(self.url)
        self.assertNotContains(response, 'name="choice"')
        self.assertContains(response, "✓ Senin seçimin")

    def test_other_member_does_not_see_delete_link(self):
        self.client.force_login(self.member)
        self.assertNotContains(self.client.get(self.url), "Anketi sil")


class PollResultsTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("ayse", "ayse@ornek.com", PASSWORD)
        self.poll = make_poll(self.owner, choices=("A", "B", "C"))
        self.a, self.b, self.c = self.poll.choices.all()

    def test_zero_votes_no_division_error(self):
        total, results = poll_results(self.poll)
        self.assertEqual(total, 0)
        self.assertEqual([r["percent"] for r in results], [0.0, 0.0, 0.0])

    def test_percentages(self):
        for i, choice in enumerate([self.a, self.a, self.b]):
            Vote.objects.create(poll=self.poll, choice=choice, voter_token=f"{i}" * 64)
        total, results = poll_results(self.poll)
        self.assertEqual(total, 3)
        self.assertEqual([r["percent"] for r in results], [66.7, 33.3, 0.0])
        self.assertEqual([r["votes"] for r in results], [2, 1, 0])

    def test_bar_width_not_localized(self):
        for i, choice in enumerate([self.a, self.a, self.b]):
            Vote.objects.create(poll=self.poll, choice=choice, voter_token=f"{i}" * 64)
        self.client.force_login(self.owner)
        response = self.client.get(reverse("poll_detail", args=[self.poll.pk]))
        self.assertContains(response, "width: 66.7%")
        self.assertContains(response, "%66,7 · 2 oy")


class PollListTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.ayse = User.objects.create_user("ayse", "ayse@ornek.com", PASSWORD)
        self.ali = User.objects.create_user("Ali", "ali@ornek.com", PASSWORD)

    def test_newest_first_with_vote_counts(self):
        old = make_poll(self.ayse, question="Eski anket mi?")
        new = make_poll(self.ali, question="Yeni anket mi?")
        Vote.objects.create(poll=old, choice=old.choices.first(), voter_token="a" * 64)
        response = self.client.get("/")
        content = response.content.decode()
        self.assertLess(content.index("Yeni anket mi?"), content.index("Eski anket mi?"))
        self.assertContains(response, "1 oy")
        self.assertContains(response, "@Ali")
        self.assertContains(response, reverse("poll_detail", args=[new.pk]))

    def test_inactive_polls_hidden(self):
        make_poll(self.ayse, question="Gizlenmiş anket", is_active=False)
        self.assertNotContains(self.client.get("/"), "Gizlenmiş anket")

    def test_pagination_20_per_page(self):
        for i in range(25):
            make_poll(self.ayse, question=f"Anket numarası {i:02d}")
        first = self.client.get("/")
        self.assertContains(first, 'class="card poll-card"', count=20)
        self.assertContains(first, "Sayfa 1 / 2")
        second = self.client.get("/?sayfa=2")
        self.assertContains(second, 'class="card poll-card"', count=5)
        self.assertContains(self.client.get("/?sayfa=abc"), "Sayfa 1 / 2")

    def test_cta_depends_on_vote(self):
        poll = make_poll(self.ayse)
        self.assertContains(self.client.get("/"), "Oy ver →")
        self.client.post(reverse("vote", args=[poll.pk]), {"choice": poll.choices.first().pk})
        self.assertContains(self.client.get("/"), "Sonuçları gör →")

    def _queries_for_feed(self, polls, login=False):
        for i in range(polls):
            poll = make_poll(self.ayse if i % 2 else self.ali, question=f"Sorgu anketi {i}")
            Vote.objects.create(poll=poll, choice=poll.choices.first(), voter_token=f"{i:064d}")
        if login:
            self.client.force_login(self.ayse)

    def test_constant_queries_anonymous(self):
        self._queries_for_feed(3)
        with self.assertNumQueries(2):  # sayım + sayfa
            self.client.get("/")
        self._queries_for_feed(10)
        with self.assertNumQueries(2):
            self.client.get("/")

    def test_constant_queries_member(self):
        self._queries_for_feed(3, login=True)
        with self.assertNumQueries(5):  # oturum + kullanıcı + sayım + sayfa + oy durumu
            self.client.get("/")
        self._queries_for_feed(10)
        with self.assertNumQueries(5):
            self.client.get("/")


class UserPollsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.ali = User.objects.create_user("Ali", "ali@ornek.com", PASSWORD)
        self.ayse = User.objects.create_user("ayse", "ayse@ornek.com", PASSWORD)
        make_poll(self.ali, question="Ali'nin anketi")
        make_poll(self.ayse, question="Ayşe'nin anketi")

    def test_lists_only_users_polls_case_insensitive(self):
        response = self.client.get("/u/ali/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "@Ali")
        self.assertContains(response, "Ali&#x27;nin anketi")
        self.assertNotContains(response, "Ayşe&#x27;nin anketi")

    def test_unknown_user_404(self):
        self.assertEqual(self.client.get("/u/yokboyle/").status_code, 404)


class PollDeleteTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user("ayse", "ayse@ornek.com", PASSWORD)
        self.other = User.objects.create_user("mehmet", "mehmet@ornek.com", PASSWORD)
        self.poll = make_poll(self.owner)
        Vote.objects.create(poll=self.poll, choice=self.poll.choices.first(), user=self.other)
        self.url = reverse("poll_delete", args=[self.poll.pk])

    def test_owner_confirms_then_deletes(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.url)
        self.assertContains(response, "Evet, sil")
        self.assertTrue(Poll.objects.exists())
        response = self.client.post(self.url)
        self.assertRedirects(response, "/u/ayse/")
        self.assertFalse(Poll.objects.exists())
        self.assertFalse(Vote.objects.exists())

    def test_other_user_cannot_delete(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertTrue(Poll.objects.exists())

    def test_anonymous_redirected_to_login(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/giris/", response["Location"])
        self.assertTrue(Poll.objects.exists())


class AgoFilterTests(TestCase):
    def render(self, value):
        from .templatetags.kararsizim import ago

        return ago(value)

    def test_just_now(self):
        from django.utils import timezone

        html = self.render(timezone.now())
        self.assertIn(">az önce</time>", html)

    def test_single_largest_unit(self):
        from datetime import timedelta

        from django.utils import timezone

        html = self.render(timezone.now() - timedelta(hours=2, minutes=5))
        self.assertIn("2\xa0saat önce", html)
        self.assertNotIn("dakika", html)

    def test_future_date_is_just_now(self):
        from datetime import timedelta

        from django.utils import timezone

        self.assertIn("az önce", self.render(timezone.now() + timedelta(minutes=3)))

    def test_time_element_has_iso_datetime(self):
        from django.utils import timezone

        html = self.render(timezone.now())
        self.assertRegex(html, r'<time datetime="\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+03:00"')

    def test_card_shows_az_once(self):
        author = get_user_model().objects.create_user("ali", "ali@ornek.com", PASSWORD)
        make_poll(author)
        response = self.client.get("/")
        self.assertContains(response, "az önce")
        self.assertNotContains(response, "0\xa0dakika")


class ErrorPageTests(TestCase):
    def test_404_page(self):
        response = self.client.get("/olmayan-sayfa/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertContains(response, "Bu sayfa yok.", status_code=404)
        self.assertContains(response, "Anketlere dön", status_code=404)

    def test_missing_poll_uses_404_page(self):
        response = self.client.get("/anket/999/")
        self.assertContains(response, "Bu sayfa yok.", status_code=404)

    def test_500_page_renders_without_context(self):
        from django.test import RequestFactory
        from django.views.defaults import server_error

        response = server_error(RequestFactory().get("/"))
        self.assertEqual(response.status_code, 500)
        self.assertIn("Bir şeyler ters gitti.", response.content.decode())


class MetaTagTests(TestCase):
    def test_default_meta(self):
        response = self.client.get("/")
        self.assertContains(response, '<meta property="og:title" content="kararsızım">', html=False)
        self.assertContains(response, 'rel="icon" href="/static/img/favicon.svg"')
        self.assertContains(response, 'name="description"')

    def test_poll_detail_og_title_is_question(self):
        author = get_user_model().objects.create_user("ali", "ali@ornek.com", PASSWORD)
        poll = make_poll(author, question="Kedi mi köpek mi?")
        response = self.client.get(f"/anket/{poll.pk}/")
        self.assertContains(response, '<meta property="og:title" content="Kedi mi köpek mi?">')
        self.assertContains(response, f'content="http://testserver/anket/{poll.pk}/"')
        self.assertContains(response, "@ali kararsız: Kedi mi köpek mi? Sen ne dersin?")

    def test_og_description_uses_poll_description(self):
        author = get_user_model().objects.create_user("ali", "ali@ornek.com", PASSWORD)
        poll = make_poll(author, description="Akşam yemeği için.")
        response = self.client.get(f"/anket/{poll.pk}/")
        self.assertContains(response, '<meta property="og:description" content="Akşam yemeği için.">')

    def test_question_is_escaped_in_meta(self):
        author = get_user_model().objects.create_user("ali", "ali@ornek.com", PASSWORD)
        poll = make_poll(author, question='"Tırnak" <b>mı</b>?')
        response = self.client.get(f"/anket/{poll.pk}/")
        self.assertContains(response, 'content="&quot;Tırnak&quot; &lt;b&gt;mı&lt;/b&gt;?"')


class AccessibilityMarkupTests(TestCase):
    def test_skip_link_and_main_target(self):
        response = self.client.get("/")
        self.assertContains(response, '<a class="skip-link" href="#icerik">İçeriğe geç</a>')
        self.assertContains(response, 'id="icerik"')

    def test_message_has_close_button(self):
        user = get_user_model().objects.create_user("ali", "ali@ornek.com", PASSWORD)
        self.client.force_login(user)
        response = self.client.post(
            "/anket/yeni/", {"question": "Hangisi olsun?", "choices": ["A", "B"]}, follow=True
        )
        self.assertContains(response, 'aria-label="Mesajı kapat"')
        self.assertContains(response, "js/messages.js")


class EnableRlsTests(TestCase):
    def test_noop_on_sqlite(self):
        from .db import enable_rls

        self.assertEqual(enable_rls(), [])

    def test_enables_rls_on_tables_without_it(self):
        from unittest import mock

        from .db import TABLES_WITHOUT_RLS, enable_rls

        cursor = mock.MagicMock()
        cursor.fetchall.return_value = [("polls_vote",), ("auth_group",)]
        connection = mock.MagicMock(vendor="postgresql")
        connection.cursor.return_value.__enter__.return_value = cursor
        connection.ops.quote_name.side_effect = lambda name: f'"{name}"'
        with mock.patch("polls.db.connections", {"default": connection}):
            self.assertEqual(enable_rls(), ["polls_vote", "auth_group"])
        executed = [call.args[0] for call in cursor.execute.call_args_list]
        self.assertEqual(executed, [
            TABLES_WITHOUT_RLS,
            'ALTER TABLE "polls_vote" ENABLE ROW LEVEL SECURITY',
            'ALTER TABLE "auth_group" ENABLE ROW LEVEL SECURITY',
        ])

    def test_connected_to_post_migrate(self):
        from django.db.models.signals import post_migrate

        from .db import enable_rls_after_migrate

        from django.apps import apps

        sender = apps.get_app_config("polls")
        # disconnect() bağlı alıcı bulursa True döner; sonra geri bağla.
        self.assertTrue(post_migrate.disconnect(sender=sender, dispatch_uid="polls_enable_rls"))
        post_migrate.connect(enable_rls_after_migrate, sender=sender, dispatch_uid="polls_enable_rls")
