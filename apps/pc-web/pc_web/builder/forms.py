from django import forms


class PCBuildForm(forms.Form):
    budget = forms.DecimalField(
        label="Presupuesto ($)",
        required=False,
        min_value=0,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "Ej: 1500"}),
    )

    region = forms.ChoiceField(
        label="Región",
        choices=[
            ("US", "Estados Unidos"),
            ("EU", "Europa"),
        ],
        initial="US",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    cpu_preference = forms.ChoiceField(
        label="Preferencia de CPU",
        choices=[
            ("any", "Sin preferencia"),
            ("intel", "Intel"),
            ("amd", "AMD"),
        ],
        initial="any",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    gpu_preference = forms.ChoiceField(
        label="Preferencia de GPU",
        choices=[
            ("any", "Sin preferencia"),
            ("nvidia", "NVIDIA"),
            ("amd", "AMD"),
        ],
        initial="any",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    primary_use = forms.ChoiceField(
        label="Uso principal",
        choices=[
            ("any", "Sin especificar"),
            ("gaming", "Gaming"),
            ("workstation", "Workstation / Edición de video"),
            ("general", "General / Oficina"),
        ],
        initial="any",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    min_ram = forms.ChoiceField(
        label="Memoria RAM mínima",
        choices=[
            ("0", "Sin preferencia"),
            ("16", "16 GB"),
            ("32", "32 GB"),
            ("64", "64 GB"),
        ],
        initial="0",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    min_storage = forms.ChoiceField(
        label="Almacenamiento mínimo",
        choices=[
            ("0", "Sin preferencia"),
            ("512", "512 GB"),
            ("1024", "1 TB"),
            ("2048", "2 TB"),
        ],
        initial="0",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    additional_notes = forms.CharField(
        label="Notas adicionales",
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 1, "placeholder": "Otras preferencias o restricciones..."}),
    )
