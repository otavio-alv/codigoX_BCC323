from django import forms


class AjustePontosForm(forms.Form):
    turma = forms.IntegerField(widget=forms.HiddenInput)
    aluna = forms.TypedChoiceField(label="Aluna", coerce=int, widget=forms.Select(attrs={"class": "campo"}))
    valor = forms.IntegerField(
        label="Pontos",
        min_value=-100,
        max_value=100,
        help_text="Use número negativo para tirar pontos (por exemplo, -5).",
        widget=forms.NumberInput(attrs={"class": "campo", "inputmode": "numeric"}),
    )
    motivo = forms.CharField(
        label="Motivo",
        max_length=200,
        widget=forms.TextInput(attrs={"class": "campo", "placeholder": "Ex.: ajudou uma colega na chamada"}),
    )

    def __init__(self, *args, alunas=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["aluna"].choices = [("", "Escolha a aluna")] + [
            (a.pk, a.get_full_name() or a.email) for a in alunas
        ]

    def clean_valor(self):
        valor = self.cleaned_data["valor"]
        if valor == 0:
            raise forms.ValidationError("O valor não pode ser zero.")
        return valor
