from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from datetime import date


from .models import Usuario, Veterinario, Dueno, Animal, Tratamiento, Intervencion
from .utils import crear_grupos_y_permisos


class RegistroVeterinarioForm(UserCreationForm):
    numero_colegiado = forms.CharField(max_length=50)

    class Meta:
        model = Usuario
        fields = ['username', 'email', 'numero_colegiado', 'password1', 'password2']

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.rol = Usuario.VETERINARIO

        if commit:
            usuario.save()
            Veterinario.objects.create(
                usuario=usuario,
                numero_colegiado=self.cleaned_data['numero_colegiado']
            )

            crear_grupos_y_permisos()
            grupo = Group.objects.get(name='Veterinarios')
            usuario.groups.add(grupo)

        return usuario


class RegistroDuenoForm(UserCreationForm):
    class Meta:
        model = Usuario
        fields = ['username', 'email', 'password1', 'password2']

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.rol = Usuario.DUENO

        if commit:
            usuario.save()
            Dueno.objects.create(usuario=usuario)

            crear_grupos_y_permisos()
            grupo = Group.objects.get(name='Dueños')
            usuario.groups.add(grupo)

        return usuario


class IntervencionForm(forms.ModelForm):
    class Meta:
        model = Intervencion
        fields = [
            'nombre',
            'descripcion',
            'tratamiento',
            'animales',
            'nivel_riesgo',
            'fecha_programada',
            'fecha_fin_recuperacion',
            'completada',
        ]

        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 5}),
            'fecha_programada': forms.DateInput(attrs={'type': 'date'}),
            'fecha_fin_recuperacion': forms.DateInput(attrs={'type': 'date'}),
            'animales': forms.SelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        self.es_edicion = kwargs.pop('es_edicion', False)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()

        nombre = cleaned_data.get('nombre')
        descripcion = cleaned_data.get('descripcion')
        tratamiento = cleaned_data.get('tratamiento')
        animales = cleaned_data.get('animales')
        nivel_riesgo = cleaned_data.get('nivel_riesgo')
        fecha_programada = cleaned_data.get('fecha_programada')
        fecha_fin_recuperacion = cleaned_data.get('fecha_fin_recuperacion')

        if nombre:
            repetidas = Intervencion.objects.filter(nombre__iexact=nombre)

            if self.instance.pk:
                repetidas = repetidas.exclude(pk=self.instance.pk)

            if repetidas.exists():
                self.add_error('nombre', 'Ya existe una intervención con ese nombre.')

        if descripcion and len(descripcion) < 100:
            self.add_error('descripcion', 'La descripción debe tener al menos 100 caracteres.')

        if tratamiento and not tratamiento.apto_para_intervenciones:
            self.add_error('tratamiento', 'El tratamiento seleccionado no es apto para intervenciones.')

        if animales:
            for animal in animales:
                edad_minima = date.today() - relativedelta(months=6)
                if animal.fecha_nacimiento > edad_minima:
                    self.add_error('animales', f'El animal {animal} tiene menos de 6 meses.')

        if nivel_riesgo is not None:
            if nivel_riesgo < 0 or nivel_riesgo > 10:
                self.add_error('nivel_riesgo', 'El nivel de riesgo debe estar entre 0 y 10.')

        if fecha_programada and fecha_fin_recuperacion:
            if fecha_programada >= fecha_fin_recuperacion:
                self.add_error(
                    'fecha_programada',
                    'La fecha programada debe ser anterior a la fecha fin de recuperación.'
                )

        if not self.es_edicion:
            if fecha_fin_recuperacion and fecha_fin_recuperacion < date.today():
                self.add_error(
                    'fecha_fin_recuperacion',
                    'La fecha fin de recuperación debe ser igual o posterior a hoy.'
                )

        return cleaned_data


class BusquedaIntervencionForm(forms.Form):
    texto = forms.CharField(required=False)

    fecha_desde = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    fecha_hasta = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    nivel_mayor = forms.IntegerField(required=False)

    animales = forms.ModelMultipleChoiceField(
        queryset=Animal.objects.all(),
        required=False,
        widget=forms.SelectMultiple()
    )

    no_completadas = forms.BooleanField(required=False)
