"""Formularios HTML con widgets explícitos para Evaluación 3."""
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db.models import Model, Q
from . import models as m
from .access import GRUPOS_SISTEMA, administrador, coordinador, perfil, actividades_visibles


class FormularioComunidad(forms.ModelForm):
    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        for name, field in self.fields.items():
            if 'class' not in field.widget.attrs:
                field.widget.attrs['class'] = 'control'
            if isinstance(field, forms.DateTimeField):
                field.widget = forms.DateTimeInput(
                    format='%Y-%m-%dT%H:%M',
                    attrs={'type': 'datetime-local', 'class': 'control', 'placeholder': 'AAAA-MM-DD HH:MM'}
                )
                field.input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%dT%H:%M:%S']
            elif isinstance(field.widget, forms.Textarea):
                field.widget.attrs.setdefault('rows', 3)
                field.widget.attrs.setdefault('class', 'control')

        if administrador(user):
            return
        p = perfil(user)
        org_id = p.organizacion_id if p else None
        for name, field in self.fields.items():
            if not isinstance(field, forms.ModelChoiceField):
                continue
            model = field.queryset.model
            if model == m.Organizacion:
                field.queryset = field.queryset.filter(pk=org_id)
            elif model in [m.Ubicacion, m.Recurso]:
                field.queryset = field.queryset.filter(organizacion_id=org_id) if coordinador(user) else field.queryset.none()
            elif model == m.Perfil:
                if name == 'coordinador':
                    field.queryset = field.queryset.filter(rol='coordinador', organizacion_id=org_id)
                elif coordinador(user):
                    field.queryset = field.queryset.filter(rol='voluntario', organizacion_id=org_id)
                else:
                    field.queryset = field.queryset.filter(usuario=user)
            elif model == m.Actividad:
                field.queryset = actividades_visibles(user)
                if coordinador(user):
                    field.queryset = field.queryset.filter(organizacion_id=org_id)
            elif model == m.Inscripcion:
                field.queryset = field.queryset.filter(actividad__organizacion_id=org_id) if coordinador(user) else field.queryset.filter(voluntario__usuario=user)

    def payload(self):
        data = {name: value.pk if isinstance(value, Model) else value for name, value in self.cleaned_data.items()}
        if 'password' in data and not data['password']:
            data.pop('password')
        return data


class OrganizacionForm(FormularioComunidad):
    class Meta:
        model = m.Organizacion
        fields = ['nombre', 'descripcion', 'correo_publico', 'activa']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'control', 'placeholder': 'Ej. Fundación Esperanza'}),
            'descripcion': forms.Textarea(attrs={'class': 'control', 'rows': 3, 'placeholder': 'Descripción de la organización...'}),
            'correo_publico': forms.EmailInput(attrs={'class': 'control', 'placeholder': 'contacto@organizacion.org'}),
            'activa': forms.CheckboxInput(attrs={'class': 'checkbox-control'}),
        }


class PerfilForm(FormularioComunidad):
    username = forms.CharField(
        label='Nombre de usuario',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'control', 'placeholder': 'usuario_voluntario'})
    )
    email = forms.EmailField(
        label='Correo',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'control', 'placeholder': 'correo@dominio.com'})
    )
    first_name = forms.CharField(
        label='Nombre',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'control', 'placeholder': 'Nombre'})
    )
    last_name = forms.CharField(
        label='Apellido',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'control', 'placeholder': 'Apellido'})
    )
    password = forms.CharField(
        label='Contraseña',
        required=False,
        strip=False,
        widget=forms.PasswordInput(attrs={'class': 'control', 'placeholder': 'Contraseña segura'}),
        help_text='Al editar, deja vacío para conservar la contraseña.'
    )

    class Meta:
        model = m.Perfil
        fields = ['username', 'email', 'first_name', 'last_name', 'password', 'rol', 'organizacion', 'telefono', 'habilidades']
        widgets = {
            'rol': forms.Select(attrs={'class': 'control'}),
            'organizacion': forms.Select(attrs={'class': 'control'}),
            'telefono': forms.TextInput(attrs={'class': 'control', 'placeholder': '+56 9 1234 5678'}),
            'habilidades': forms.Textarea(attrs={'class': 'control', 'rows': 3, 'placeholder': 'Habilidades del voluntario...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            for field in ['username', 'email', 'first_name', 'last_name']:
                self.initial[field] = getattr(self.instance.usuario, field)
        else:
            self.fields['password'].required = True
        if not administrador(self.user):
            for name in ['rol', 'organizacion']:
                self.fields[name].disabled = True


class CategoriaForm(FormularioComunidad):
    class Meta:
        model = m.Categoria
        fields = ['nombre', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'control', 'placeholder': 'Ej. Medio Ambiente'}),
            'descripcion': forms.Textarea(attrs={'class': 'control', 'rows': 3, 'placeholder': 'Descripción de la categoría...'}),
        }


class UbicacionForm(FormularioComunidad):
    class Meta:
        model = m.Ubicacion
        fields = ['organizacion', 'nombre', 'direccion', 'comuna']
        widgets = {
            'organizacion': forms.Select(attrs={'class': 'control'}),
            'nombre': forms.TextInput(attrs={'class': 'control', 'placeholder': 'Ej. Sede Comunitaria Norte'}),
            'direccion': forms.TextInput(attrs={'class': 'control', 'placeholder': 'Av. Principal 123'}),
            'comuna': forms.TextInput(attrs={'class': 'control', 'placeholder': 'Ej. Santiago'}),
        }


class ActividadForm(FormularioComunidad):
    class Meta:
        model = m.Actividad
        fields = ['titulo', 'descripcion', 'organizacion', 'coordinador', 'categoria', 'ubicacion', 'inicio', 'fin', 'cupos', 'publica', 'estado']
        widgets = {
            'titulo': forms.TextInput(attrs={'class': 'control', 'placeholder': 'Ej. Limpieza de Playa'}),
            'descripcion': forms.Textarea(attrs={'class': 'control', 'rows': 3, 'placeholder': 'Detalles de la jornada comunitaria...'}),
            'organizacion': forms.Select(attrs={'class': 'control'}),
            'coordinador': forms.Select(attrs={'class': 'control'}),
            'categoria': forms.Select(attrs={'class': 'control'}),
            'ubicacion': forms.Select(attrs={'class': 'control'}),
            'inicio': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local', 'class': 'control'}),
            'fin': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local', 'class': 'control'}),
            'cupos': forms.NumberInput(attrs={'class': 'control', 'placeholder': '20', 'min': 1}),
            'publica': forms.CheckboxInput(attrs={'class': 'checkbox-control'}),
            'estado': forms.Select(attrs={'class': 'control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and (self.instance.inscripciones.exists() or self.instance.asignaciones.exists()):
            for name in ['inicio', 'fin']:
                self.fields[name].disabled = True
                self.fields[name].widget.supports_microseconds = True
                self.fields[name].help_text = 'La fecha se conserva porque existen inscripciones o recursos asociados.'


class InscripcionForm(FormularioComunidad):
    class Meta:
        model = m.Inscripcion
        fields = ['actividad', 'voluntario', 'estado', 'observaciones']
        widgets = {
            'actividad': forms.Select(attrs={'class': 'control'}),
            'voluntario': forms.Select(attrs={'class': 'control'}),
            'estado': forms.Select(attrs={'class': 'control'}),
            'observaciones': forms.Textarea(attrs={'class': 'control', 'rows': 3, 'placeholder': 'Observaciones de la inscripción...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not administrador(self.user) and not coordinador(self.user):
            self.initial['voluntario'] = perfil(self.user)
            self.fields['voluntario'].disabled = True


class AsistenciaForm(FormularioComunidad):
    class Meta:
        model = m.Asistencia
        fields = ['inscripcion', 'horas', 'observaciones']
        widgets = {
            'inscripcion': forms.Select(attrs={'class': 'control'}),
            'horas': forms.NumberInput(attrs={'class': 'control', 'placeholder': '4.0', 'step': '0.25', 'min': '0'}),
            'observaciones': forms.Textarea(attrs={'class': 'control', 'rows': 3, 'placeholder': 'Observaciones del cumplimiento...'}),
        }


class RecursoForm(FormularioComunidad):
    class Meta:
        model = m.Recurso
        fields = ['organizacion', 'nombre', 'cantidad_total', 'descripcion']
        widgets = {
            'organizacion': forms.Select(attrs={'class': 'control'}),
            'nombre': forms.TextInput(attrs={'class': 'control', 'placeholder': 'Ej. Palas y rastrillos'}),
            'cantidad_total': forms.NumberInput(attrs={'class': 'control', 'placeholder': '10', 'min': 1}),
            'descripcion': forms.Textarea(attrs={'class': 'control', 'rows': 3, 'placeholder': 'Detalle del material o recurso...'}),
        }


class AsignacionRecursoForm(FormularioComunidad):
    class Meta:
        model = m.AsignacionRecurso
        fields = ['actividad', 'recurso', 'cantidad', 'activa']
        widgets = {
            'actividad': forms.Select(attrs={'class': 'control'}),
            'recurso': forms.Select(attrs={'class': 'control'}),
            'cantidad': forms.NumberInput(attrs={'class': 'control', 'placeholder': '2', 'min': 1}),
            'activa': forms.CheckboxInput(attrs={'class': 'checkbox-control'}),
        }


class IncidenciaForm(FormularioComunidad):
    class Meta:
        model = m.Incidencia
        fields = ['actividad', 'descripcion', 'estado', 'resolucion']
        widgets = {
            'actividad': forms.Select(attrs={'class': 'control'}),
            'descripcion': forms.Textarea(attrs={'class': 'control', 'rows': 3, 'placeholder': 'Detalle de la incidencia o dificultad...'}),
            'estado': forms.Select(attrs={'class': 'control'}),
            'resolucion': forms.Textarea(attrs={'class': 'control', 'rows': 3, 'placeholder': 'Acciones tomadas para resolver...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not administrador(self.user) and not coordinador(self.user):
            if not self.instance.pk:
                self.initial['estado'] = m.Incidencia.Estado.ABIERTA
            for name in ['estado', 'resolucion']:
                self.fields[name].disabled = True
                self.fields[name].help_text = 'Solo un coordinador o administrador gestiona el estado y resolución.'


class GrupoForm(forms.ModelForm):
    """Formulario de administración de grupos Django (exclusivo para administradores)."""

    permissions = forms.ModelMultipleChoiceField(
        label='Permisos del sistema',
        queryset=Permission.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'checkbox-list'}),
        help_text='Habilitan acciones dentro del rol y organización del usuario. Los permisos de sus grupos y los directos se suman.'
    )
    usuarios = forms.ModelMultipleChoiceField(
        label='Usuarios asignados',
        queryset=get_user_model().objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'checkbox-list'}),
    )

    class Meta:
        model = Group
        fields = ['name', 'permissions', 'usuarios']
        labels = {'name': 'Nombre del grupo'}
        widgets = {
            'name': forms.TextInput(attrs={'class': 'control', 'placeholder': 'Ej. Comité de Revisión'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields['permissions'].queryset = Permission.objects.filter(
            Q(content_type__app_label='comunidad')
            | Q(content_type__app_label='auth', content_type__model='group')
        ).select_related('content_type').order_by('content_type__app_label', 'codename')
        self.fields['usuarios'].queryset = get_user_model().objects.order_by('username')
        if self.instance.pk:
            self.fields['usuarios'].initial = self.instance.user_set.all()
        self.grupo_sistema = self.instance.name in GRUPOS_SISTEMA
        if self.grupo_sistema:
            for field in ['name', 'usuarios']:
                self.fields[field].disabled = True
            self.fields['name'].help_text = 'Nombre reservado. Puedes editar sus permisos.'
            self.fields['usuarios'].help_text = 'Se asignan automáticamente según el perfil de cada usuario.'

    def clean_name(self):
        name = self.cleaned_data['name']
        original = Group.objects.filter(pk=self.instance.pk).values_list('name', flat=True).first()
        if name in GRUPOS_SISTEMA and name != original:
            raise forms.ValidationError('Este nombre está reservado para un grupo del sistema.')
        return name

    def save(self, commit=True):
        group = super().save(commit=commit)
        if commit and not self.grupo_sistema:
            group.user_set.set(self.cleaned_data['usuarios'])
        return group
