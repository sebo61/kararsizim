from django import forms

from .models import MAX_CHOICES, MIN_CHOICES, Choice, Poll

CHOICE_MAX_LENGTH = Choice._meta.get_field("text").max_length


class ChoiceListWidget(forms.Widget):
    """Aynı ada sahip çoklu input'ların değerlerini liste olarak okur."""

    def value_from_datadict(self, data, files, name):
        if hasattr(data, "getlist"):
            return data.getlist(name)
        value = data.get(name, [])
        return value if isinstance(value, list) else [value]


class ChoiceListField(forms.Field):
    """Seçenekleri temizler: boşları atar, 2–5 ve tekrar kurallarını uygular."""

    widget = ChoiceListWidget

    def to_python(self, value):
        return [str(item).strip() for item in (value or [])]

    def validate(self, value):
        # Boş satırlar (JS kapalıyken doldurulmayan alanlar) yok sayılır.
        texts = [text for text in value if text]
        if len(texts) < MIN_CHOICES:
            raise forms.ValidationError(f"En az {MIN_CHOICES} seçenek gir.")
        if len(texts) > MAX_CHOICES:
            raise forms.ValidationError(f"En fazla {MAX_CHOICES} seçenek girebilirsin.")
        if any(len(text) > CHOICE_MAX_LENGTH for text in texts):
            raise forms.ValidationError(
                f"Her seçenek en fazla {CHOICE_MAX_LENGTH} karakter olabilir."
            )
        seen = set()
        for text in texts:
            # "İ".casefold() "i" + birleşik nokta (U+0307) verir; noktayı at ki "SİNEMA" = "sinema".
            key = text.casefold().replace("\u0307", "")
            if key in seen:
                raise forms.ValidationError(f"“{text}” seçeneği birden fazla kez yazılmış.")
            seen.add(key)

    def clean(self, value):
        value = super().clean(value)
        return [text for text in value if text]


class PollForm(forms.ModelForm):
    choices = ChoiceListField(
        label="Seçenekler",
        required=False,
        help_text=f"{MIN_CHOICES} ile {MAX_CHOICES} arasında seçenek gir.",
    )

    class Meta:
        model = Poll
        fields = ("question", "description")
        labels = {"question": "Soru", "description": "Açıklama (isteğe bağlı)"}
        help_texts = {"description": "Biraz bağlam ver: en fazla 500 karakter."}
        widgets = {
            "question": forms.TextInput(
                attrs={"placeholder": "Bu akşam ne yapsam?", "autofocus": True}
            ),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def choice_rows(self):
        """Şablonda çizilecek seçenek değerleri: girilenler + 5'e tamamlanan boşlar."""
        values = self["choices"].value() or []
        values = [str(v) for v in values if str(v).strip()][:MAX_CHOICES]
        return values + [""] * (MAX_CHOICES - len(values))
