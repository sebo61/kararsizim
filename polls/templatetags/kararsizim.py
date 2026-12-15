from datetime import timedelta

from django import template
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.html import format_html
from django.utils.timesince import timesince

register = template.Library()


@register.filter
def ago(value):
    """Tarihi "az önce" / "3 saat önce" biçiminde <time> öğesi olarak yazar.

    Django'nun `timesince` süzgeci "2 saat, 5 dakika" ve bir dakikadan kısa
    sürelerde "0 dakika" döner; burada yalnızca en büyük birim gösterilir.
    """
    if not value:
        return ""
    now = timezone.now()
    if now - value < timedelta(minutes=1):
        text = "az önce"
    else:
        text = f"{timesince(value, now, depth=1)} önce"
    local = timezone.localtime(value)
    return format_html(
        '<time datetime="{}" title="{}">{}</time>',
        local.isoformat(timespec="seconds"),
        date_format(local, "DATETIME_FORMAT"),
        text,
    )
