from django import forms

from craft1.forms import LongTextField

from .models import Report

MAX_COMMENT_LENGTH = 1000


class ReportForm(forms.ModelForm):
    reason = forms.ChoiceField(
        label="Reason",
        choices=Report.Reason.choices,
        widget=forms.RadioSelect,
    )
    comment = LongTextField(
        label="Comment (optional)",
        required=False,
        max_length=MAX_COMMENT_LENGTH,
        help_text=f"What is wrong? Up to {MAX_COMMENT_LENGTH} characters.",
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    class Meta:
        model = Report
        fields = ["reason", "comment"]


class HideForm(forms.Form):
    reason = forms.CharField(
        label="Reason shown to the owner",
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3, "cols": 60}),
    )
