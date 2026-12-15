from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CHOICE_MAX_LENGTH, PollForm
from .models import MAX_CHOICES, MIN_CHOICES, Choice, Poll


def poll_list(request):
    # Faz 0: yer tutucu ana sayfa. Anket akışı Faz 3'te gelecek.
    return render(request, "polls/list.html")


def poll_detail(request, pk):
    # Faz 2: yalnızca soruyu ve seçenekleri gösterir. Oylama Faz 3'te gelecek.
    poll = get_object_or_404(
        Poll.objects.select_related("author").prefetch_related("choices"),
        pk=pk,
        is_active=True,
    )
    return render(request, "polls/detail.html", {"poll": poll})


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
