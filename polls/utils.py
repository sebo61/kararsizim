"""Anonim oy çerezi ve sonuç hesaplama yardımcıları (bkz. doküman bölüm 5)."""

import hashlib
import uuid

from django.conf import settings
from django.db.models import Count

VOTER_COOKIE = "kv_voter"
VOTER_SALT = "kararsizim.voter"
VOTER_MAX_AGE = 365 * 24 * 60 * 60


def hash_voter_id(voter_id):
    return hashlib.sha256(voter_id.encode()).hexdigest()


def get_voter_id(request):
    """İmzası geçerli çerezdeki UUID'yi döndürür; yoksa veya bozuksa None."""
    return request.get_signed_cookie(VOTER_COOKIE, default=None, salt=VOTER_SALT)


def new_voter_id():
    return uuid.uuid4().hex


def set_voter_cookie(response, voter_id):
    response.set_signed_cookie(
        VOTER_COOKIE,
        voter_id,
        salt=VOTER_SALT,
        max_age=VOTER_MAX_AGE,
        httponly=True,
        samesite="Lax",
        secure=not settings.DEBUG,
    )


def voter_lookup(request):
    """Ziyaretçinin oylarını bulmak için filtre; tanınmıyorsa None."""
    if request.user.is_authenticated:
        return {"user": request.user}
    voter_id = get_voter_id(request)
    if voter_id:
        return {"voter_token": hash_voter_id(voter_id)}
    return None


def poll_results(poll):
    """Seçenek başına oy ve yüzde. 0 oyda yüzdeler 0 olur."""
    choices = list(poll.choices.annotate(vote_count=Count("votes")).order_by("order"))
    total = sum(choice.vote_count for choice in choices)
    results = [
        {
            "id": choice.pk,
            "text": choice.text,
            "order": choice.order,
            "votes": choice.vote_count,
            "percent": round(choice.vote_count * 100 / total, 1) if total else 0.0,
        }
        for choice in choices
    ]
    return total, results
