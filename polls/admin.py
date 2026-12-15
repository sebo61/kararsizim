from django.contrib import admin

from .models import MAX_CHOICES, MIN_CHOICES, Choice, Poll, Vote


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 0
    min_num = MIN_CHOICES
    max_num = MAX_CHOICES
    validate_min = True
    validate_max = True


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ("question", "author", "created_at", "is_active")
    list_filter = ("is_active", "created_at")
    list_editable = ("is_active",)
    search_fields = ("question", "author__username")
    list_select_related = ("author",)
    raw_id_fields = ("author",)
    inlines = [ChoiceInline]


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ("poll", "choice", "user", "created_at")
    list_select_related = ("poll", "choice", "user")
    raw_id_fields = ("poll", "choice", "user")
    readonly_fields = ("voter_token", "created_at")
