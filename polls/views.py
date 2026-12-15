from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CHOICE_MAX_LENGTH, PollForm
from .models import MAX_CHOICES, MIN_CHOICES, Choice, Poll, Vote
from .utils import (
    get_voter_id,
    hash_voter_id,
    new_voter_id,
    poll_results,
    set_voter_cookie,
    voter_lookup,
)

POLLS_PER_PAGE = 20
ALREADY_VOTED = "Bu ankete zaten oy verdiniz."


def _poll_page(request, queryset):
    """Anket kartları için sayfa: sabit sayıda sorgu (sayım + sayfa + oy durumu)."""
    # annotate (GROUP BY) Meta.ordering'i uygulamaz; sıralama açıkça verilir.
    queryset = (
        queryset.filter(is_active=True)
        .select_related("author")
        .annotate(total_votes=Count("votes"))
        .order_by("-created_at", "-id")
    )
    page = Paginator(queryset, POLLS_PER_PAGE).get_page(request.GET.get("sayfa"))
    lookup = voter_lookup(request)
    voted_ids = set()
    if lookup and page.object_list:
        voted_ids = set(
            Vote.objects.filter(poll__in=page.object_list, **lookup).values_list(
                "poll_id", flat=True
            )
        )
    user_id = request.user.pk if request.user.is_authenticated else None
    for poll in page.object_list:
        poll.show_results = poll.pk in voted_ids or poll.author_id == user_id
    return page


def poll_list(request):
    page = _poll_page(request, Poll.objects.all())
    return render(request, "polls/list.html", {"page": page})


def user_polls(request, username):
    author = get_object_or_404(get_user_model(), username__iexact=username)
    page = _poll_page(request, author.polls.all())
    return render(request, "polls/user_polls.html", {"author": author, "page": page})


def poll_detail(request, pk):
    poll = get_object_or_404(Poll.objects.select_related("author"), pk=pk, is_active=True)
    lookup = voter_lookup(request)
    vote = Vote.objects.filter(poll=poll, **lookup).first() if lookup else None
    is_owner = request.user.is_authenticated and poll.author_id == request.user.pk
    show_results = vote is not None or is_owner
    if show_results:
        total, results = poll_results(poll)
    else:
        total, results = poll.votes.count(), None
    return render(
        request,
        "polls/detail.html",
        {
            "poll": poll,
            "choices": poll.choices.all(),
            "results": results,
            "total": total,
            "voted_choice_id": vote.choice_id if vote else None,
            "show_results": show_results,
            "show_form": vote is None,
            "is_owner": is_owner,
        },
    )


def _wants_json(request):
    return "application/json" in request.headers.get("Accept", "")


def _vote_error(request, poll, message, status):
    if _wants_json(request):
        return JsonResponse({"ok": False, "error": message}, status=status)
    messages.error(request, message)
    return redirect("poll_detail", pk=poll.pk)


@require_POST
def vote(request, pk):
    poll = get_object_or_404(Poll, pk=pk, is_active=True)

    try:
        choice_id = int(request.POST.get("choice", ""))
    except ValueError:
        return _vote_error(request, poll, "Bir seçenek seç.", 400)
    # Seçenek bu ankete ait olmalı.
    choice = Choice.objects.filter(pk=choice_id, poll=poll).first()
    if choice is None:
        return _vote_error(request, poll, "Geçersiz seçenek.", 400)

    new_cookie = None
    if request.user.is_authenticated:
        voter = {"user": request.user}
    else:
        voter_id = get_voter_id(request)
        if voter_id is None:
            voter_id = new_cookie = new_voter_id()
        voter = {"voter_token": hash_voter_id(voter_id)}

    try:
        with transaction.atomic():
            Vote.objects.create(poll=poll, choice=choice, **voter)
    except IntegrityError:
        return _vote_error(request, poll, ALREADY_VOTED, 409)

    if _wants_json(request):
        total, results = poll_results(poll)
        response = JsonResponse(
            {
                "ok": True,
                "total": total,
                "voted_choice_id": choice.pk,
                "results": [
                    {k: r[k] for k in ("id", "text", "votes", "percent")} for r in results
                ],
            }
        )
    else:
        messages.success(request, "Oyun kaydedildi.")
        response = redirect("poll_detail", pk=poll.pk)
    if new_cookie:
        set_voter_cookie(response, new_cookie)
    return response


@login_required
def poll_create(request):
    if request.method == "POST":
        form = PollForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                poll = form.save(commit=False)
                poll.author = request.user
                poll.save()
                Choice.objects.bulk_create(
                    Choice(poll=poll, text=text, order=index)
                    for index, text in enumerate(form.cleaned_data["choices"])
                )
            messages.success(request, "Anketin yayında!")
            return redirect("poll_detail", pk=poll.pk)
    else:
        form = PollForm()
    return render(
        request,
        "polls/create.html",
        {
            "form": form,
            "min_choices": MIN_CHOICES,
            "max_choices": MAX_CHOICES,
            "choice_max_length": CHOICE_MAX_LENGTH,
        },
    )


@login_required
def poll_delete(request, pk):
    # Başkasının anketi için 404: yalnızca sahibi silebilir.
    poll = get_object_or_404(Poll, pk=pk, author=request.user)
    if request.method == "POST":
        poll.delete()
        messages.success(request, "Anket silindi.")
        return redirect("user_polls", username=request.user.username)
    return render(request, "polls/delete.html", {"poll": poll})
