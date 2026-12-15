from django.conf import settings
from django.core.validators import MaxValueValidator, MinLengthValidator
from django.db import models

MIN_CHOICES = 2
MAX_CHOICES = 5


class Poll(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="polls",
        verbose_name="yazar",
    )
    question = models.CharField(
        "soru",
        max_length=140,
        validators=[MinLengthValidator(5, "Soru en az 5 karakter olmalı.")],
    )
    description = models.TextField("açıklama", max_length=500, blank=True)
    created_at = models.DateTimeField("oluşturulma", auto_now_add=True, db_index=True)
    is_active = models.BooleanField("yayında", default=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "anket"
        verbose_name_plural = "anketler"

    def __str__(self):
        return self.question


class Choice(models.Model):
    poll = models.ForeignKey(
        Poll, on_delete=models.CASCADE, related_name="choices", verbose_name="anket"
    )
    text = models.CharField("metin", max_length=80)
    order = models.PositiveSmallIntegerField(
        "sıra", validators=[MaxValueValidator(MAX_CHOICES - 1)]
    )

    class Meta:
        ordering = ["order"]
        verbose_name = "seçenek"
        verbose_name_plural = "seçenekler"
        constraints = [
            models.UniqueConstraint(fields=["poll", "order"], name="unique_choice_order"),
        ]

    def __str__(self):
        return self.text


def anonymize_votes(collector, field, sub_objs, using):
    """Üye silinince oyları korunur: `user` boşalır, her üyeye rastgele bir token verilir.

    İki alan tek UPDATE ile değişir; böylece "user ya da voter_token dolu" kısıtı
    hiçbir an bozulmaz ve oy kimseye bağlanamaz.
    """
    from .utils import hash_voter_id, new_voter_id

    by_user = {}
    for vote in sub_objs:
        by_user.setdefault(vote.user_id, []).append(vote.pk)
    for pks in by_user.values():
        field.model._base_manager.using(using).filter(pk__in=pks).update(
            user=None, voter_token=hash_voter_id(new_voter_id())
        )


class Vote(models.Model):
    poll = models.ForeignKey(
        Poll, on_delete=models.CASCADE, related_name="votes", verbose_name="anket"
    )
    choice = models.ForeignKey(
        Choice, on_delete=models.CASCADE, related_name="votes", verbose_name="seçenek"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=anonymize_votes,
        null=True,
        blank=True,
        related_name="votes",
        verbose_name="üye",
    )
    # Anonim oy: çerezdeki UUID'nin SHA-256 hash'i (çerezin kendisi saklanmaz).
    voter_token = models.CharField("anonim token", max_length=64, null=True, blank=True, db_index=True)
    created_at = models.DateTimeField("oluşturulma", auto_now_add=True)

    class Meta:
        verbose_name = "oy"
        verbose_name_plural = "oylar"
        constraints = [
            models.UniqueConstraint(
                fields=["poll", "user"],
                condition=models.Q(user__isnull=False),
                name="one_vote_per_user",
            ),
            models.UniqueConstraint(
                fields=["poll", "voter_token"],
                condition=models.Q(voter_token__isnull=False),
                name="one_vote_per_token",
            ),
            models.CheckConstraint(
                condition=models.Q(user__isnull=False) | models.Q(voter_token__isnull=False),
                name="vote_has_voter",
            ),
        ]

    def __str__(self):
        return f"{self.poll_id} → {self.choice_id}"
