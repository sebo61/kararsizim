from django.shortcuts import render


def poll_list(request):
    # Faz 0: yer tutucu ana sayfa. Anket akışı Faz 3'te gelecek.
    return render(request, "polls/list.html")
