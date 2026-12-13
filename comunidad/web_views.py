import datetime
import json
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import Group
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.http import HttpResponseRedirect, HttpResponseBadRequest
from django.urls import NoReverseMatch, reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView
from rest_framework.exceptions import ValidationError, PermissionDenied as APIPermissionDenied

from . import models as m
from .access import GRUPOS_SISTEMA, administrador
from .forms import GrupoForm
from .views import AuditoriaViewSet, audit
from .web_services import (ENTIDADES, viewset, puede_escribir, guardar, eliminar,
                           menu_para, permiso_entidad)


class BienvenidaView(TemplateView):
    template_name = 'comunidad/bienvenida.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titulo='Bienvenida',
            menu=menu_para(self.request.user),
        )
        return context


def etiqueta(obj):
    if isinstance(obj, m.EventoAuditoria):
        return f'{obj.entidad} #{obj.objeto_id} ({obj.accion})'
    for name in ['titulo', 'nombre', 'name', 'usuario']:
        if hasattr(obj, name):
            return str(getattr(obj, name))
    if hasattr(obj, 'actividad'):
        return f'{obj.actividad} · #{obj.pk}'
    return f'Registro #{obj.pk}'


def errores_formulario(form, detail):
    if isinstance(detail, dict):
        for field, errors in detail.items():
            errores = errors if isinstance(errors, list) else [errors]
            for error in errores:
                form.add_error(field if field in form.fields else None, str(error))
    else:
        for error in detail if isinstance(detail, list) else [detail]:
            form.add_error(None, str(error))


def _safe_reverse(name, args=None):
    try:
        return reverse(name, args=args or [])
    except NoReverseMatch:
        return None


class EntidadMixin(LoginRequiredMixin, PermissionRequiredMixin):
    login_url = reverse_lazy('web:login')
    entidad = None
    accion = None

    def get_permission_required(self):
        return (permiso_entidad(self.entidad, self.accion or 'ver'),)

    def has_permission(self):
        return (super().has_permission()
                and puede_escribir(self.entidad, self.request.user, self.accion or 'ver'))

    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except APIPermissionDenied as exc:
            raise PermissionDenied(str(exc.detail)) from exc
        except ValidationError:
            return HttpResponseBadRequest('Filtros inválidos. Revisa los identificadores y las fechas.')

    def get_queryset(self):
        qs = viewset(self.entidad, self.request).get_queryset().order_by('pk')
        if self.accion in ['editar', 'eliminar'] and not self.request.user.is_superuser:
            if self.entidad == 'actividades':
                qs = qs.filter(organizacion=self.request.user.perfil.organizacion)
        return qs

    def get_form_class(self):
        return ENTIDADES[self.entidad][1]

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        # DeleteView usa un Form vacío para confirmar, no un ModelForm.
        if self.accion != 'eliminar':
            kwargs['user'] = self.request.user
        return kwargs

    def get_success_url(self):
        return reverse(f'web:{self.entidad}_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        puede_crear = puede_escribir(self.entidad, self.request.user, 'crear')
        context.update(
            titulo=ENTIDADES[self.entidad][0],
            entidad=self.entidad,
            menu=menu_para(self.request.user),
            list_url=reverse(f'web:{self.entidad}_list'),
            create_url=_safe_reverse(f'web:{self.entidad}_create') if puede_crear else None,
            puede_crear=puede_crear,
        )
        obj = getattr(self, 'object', None)
        if obj:
            puede_editar = puede_escribir(self.entidad, self.request.user, 'editar', obj)
            puede_eliminar = puede_escribir(self.entidad, self.request.user, 'eliminar', obj)
            context.update(
                etiqueta=etiqueta(obj),
                detail_url=reverse(f'web:{self.entidad}_detail', args=[obj.pk]),
                edit_url=_safe_reverse(f'web:{self.entidad}_update', [obj.pk]) if puede_editar else None,
                delete_url=_safe_reverse(f'web:{self.entidad}_delete', [obj.pk]) if puede_eliminar else None,
                puede_editar=puede_editar,
                puede_eliminar=puede_eliminar,
            )
        return context


class ListaView(EntidadMixin, ListView):
    template_name = 'comunidad/registro_list.html'
    paginate_by = 12

    def get_queryset(self):
        qs = super().get_queryset()
        query = self.request.GET.get('q', '').strip()
        if query:
            fields = [f.name for f in qs.model._meta.fields if f.name in ['nombre', 'titulo', 'descripcion', 'observaciones', 'habilidades']]
            condition = Q(pk__in=[])
            for field in fields:
                condition |= Q(**{field+'__icontains': query})
            if self.entidad == 'perfiles':
                condition |= Q(usuario__username__icontains=query)
            qs = qs.filter(condition)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '')
        context['filas'] = [(obj.pk, etiqueta(obj), getattr(obj, 'estado', ''), reverse(f'web:{self.entidad}_detail', args=[obj.pk])) for obj in context['object_list']]
        return context


class DetalleView(EntidadMixin, DetailView):
    template_name = 'comunidad/registro_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fields = []
        for field in self.object._meta.fields:
            value = getattr(self.object, field.name)
            if field.choices:
                value = getattr(self.object, 'get_'+field.name+'_display')()
            if isinstance(value, bool):
                value = 'Sí' if value else 'No'
            elif isinstance(value, (datetime.datetime, datetime.date)):
                if isinstance(value, datetime.datetime):
                    if timezone.is_aware(value):
                        local_dt = timezone.localtime(value)
                    else:
                        local_dt = value
                    value = local_dt.strftime('%d/%m/%Y %H:%M')
                else:
                    value = value.strftime('%d/%m/%Y')
            fields.append((field.verbose_name, value if value is not None and value != '' else '—'))
        context['campos'] = fields
        return context


class GuardarMixin:
    def form_valid(self, form):
        try:
            self.object = guardar(self.entidad, self.request, form.payload(), self.object.pk if self.object else None)
        except APIPermissionDenied as exc:
            raise PermissionDenied(str(exc.detail)) from exc
        except ValidationError as exc:
            errores_formulario(form, exc.detail)
            return self.form_invalid(form)
        except IntegrityError:
            form.add_error(None, 'El registro viola una restricción de integridad. Revisa los datos.')
            return self.form_invalid(form)
        messages.success(self.request, 'Registro creado correctamente.' if self.accion == 'crear' else 'Cambios guardados correctamente.')
        return HttpResponseRedirect(reverse(f'web:{self.entidad}_detail', args=[self.object.pk]))


class CrearView(GuardarMixin, EntidadMixin, CreateView):
    accion = 'crear'
    template_name = 'comunidad/registro_form.html'


class EditarView(GuardarMixin, EntidadMixin, UpdateView):
    accion = 'editar'
    template_name = 'comunidad/registro_form.html'


class EliminarView(EntidadMixin, DeleteView):
    accion = 'eliminar'
    template_name = 'comunidad/registro_confirm_delete.html'

    def get_form_class(self):
        return DeleteView.form_class

    def form_valid(self, form):
        try:
            eliminar(self.entidad, self.request, self.object.pk)
        except APIPermissionDenied as exc:
            raise PermissionDenied(str(exc.detail)) from exc
        except ProtectedError:
            form.add_error(None, 'Hay registros relacionados. Conserva el historial y cambia el estado en lugar de eliminar.')
            return self.form_invalid(form)
        except ValidationError as exc:
            errores_formulario(form, exc.detail)
            return self.form_invalid(form)
        except IntegrityError:
            form.add_error(None, 'No se pudo eliminar debido a una restricción de integridad.')
            return self.form_invalid(form)
        messages.success(self.request, 'Registro eliminado correctamente.')
        return HttpResponseRedirect(self.get_success_url())


class IniciarSesionView(LoginView):
    template_name = 'registration/login.html'

    def get_default_redirect_url(self):
        return reverse('web:actividades_list')


class CerrarSesionView(LogoutView):
    http_method_names = ['post', 'options']
    next_page = reverse_lazy('web:login')


# ══════════════════════════════════════════════════════════════
#  AUDITORÍA (SOLO LECTURA)
# ══════════════════════════════════════════════════════════════

class AuditoriaWebMixin(LoginRequiredMixin, PermissionRequiredMixin):
    login_url = reverse_lazy('web:login')
    entidad = 'auditoria'
    permission_required = 'comunidad.view_eventoauditoria'

    def has_permission(self):
        return super().has_permission() and puede_escribir('auditoria', self.request.user, 'ver')

    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except APIPermissionDenied as exc:
            raise PermissionDenied(str(exc.detail)) from exc
        except ValidationError:
            return HttpResponseBadRequest('Filtros inválidos. Revisa los identificadores y las fechas.')

    def get_queryset(self):
        view = AuditoriaViewSet()
        view.request = SimpleNamespaceUser(self.request.user, self.request.GET)
        view.format_kwarg = None
        view.args, view.kwargs = (), {}
        return view.get_queryset()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titulo='Auditoría (solo lectura)',
            entidad='auditoria',
            menu=menu_para(self.request.user),
            list_url=reverse('web:auditoria_list'),
            create_url=None,
            puede_crear=False,
        )
        obj = getattr(self, 'object', None)
        if obj:
            context.update(
                etiqueta=etiqueta(obj),
                detail_url=reverse('web:auditoria_detail', args=[obj.pk]),
                edit_url=None,
                delete_url=None,
                puede_editar=False,
                puede_eliminar=False,
            )
        return context


class SimpleNamespaceUser:
    def __init__(self, user, query_params):
        self.user = user
        self.query_params = query_params


class AuditoriaListView(AuditoriaWebMixin, ListView):
    """Listado de eventos de auditoría (solo lectura para administrador y coordinador)."""
    template_name = 'comunidad/registro_list.html'
    paginate_by = 15

    def get_queryset(self):
        qs = super().get_queryset()
        query = self.request.GET.get('q', '').strip()
        if query:
            qs = qs.filter(
                Q(entidad__icontains=query)
                | Q(accion__icontains=query)
                | Q(actor_nombre__icontains=query)
            )
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '')
        context['filas'] = [
            (obj.pk, f'{obj.entidad} #{obj.objeto_id} · {obj.actor_nombre}', obj.accion, reverse('web:auditoria_detail', args=[obj.pk]))
            for obj in context['object_list']
        ]
        return context


class AuditoriaDetailView(AuditoriaWebMixin, DetailView):
    """Detalle inmutable de un evento de auditoría."""
    template_name = 'comunidad/registro_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        obj = self.object
        fecha_local = timezone.localtime(obj.fecha).strftime('%d/%m/%Y %H:%M') if timezone.is_aware(obj.fecha) else obj.fecha.strftime('%d/%m/%Y %H:%M')
        context['campos'] = [
            ('Entidad', obj.entidad),
            ('Objeto ID', obj.objeto_id),
            ('Organización ID', obj.organizacion_id if obj.organizacion_id is not None else '—'),
            ('Acción', obj.get_accion_display()),
            ('Actor', obj.actor_nombre),
            ('Fecha', fecha_local),
            ('Estado anterior', obj.estado_anterior or '—'),
            ('Estado nuevo', obj.estado_nuevo or '—'),
            ('Snapshot anterior', json.dumps(obj.anterior, ensure_ascii=False, indent=2) if obj.anterior else '—'),
            ('Snapshot posterior', json.dumps(obj.posterior, ensure_ascii=False, indent=2) if obj.posterior else '—'),
        ]
        return context


# ══════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN DE GRUPOS (EXCLUSIVO ADMINISTRADOR)
# ══════════════════════════════════════════════════════════════

class AdminRequiredMixin(LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin):
    """Restringe el acceso únicamente a superusuarios autorizados."""
    login_url = reverse_lazy('web:login')
    entidad = 'grupos'
    accion = 'ver'

    def get_permission_required(self):
        return (permiso_entidad(self.entidad, self.accion),)

    def test_func(self):
        return administrador(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titulo='Grupos de Django',
            entidad='grupos',
            menu=menu_para(self.request.user),
            list_url=reverse('web:grupos_list'),
            create_url=reverse('web:grupos_create'),
            puede_crear=True,
        )
        obj = getattr(self, 'object', None)
        if obj:
            context.update(
                etiqueta=obj.name,
                detail_url=reverse('web:grupos_detail', args=[obj.pk]),
                edit_url=reverse('web:grupos_update', args=[obj.pk]),
                delete_url=reverse('web:grupos_delete', args=[obj.pk]),
                puede_editar=True,
                puede_eliminar=obj.name not in GRUPOS_SISTEMA,
            )
        return context


def _snapshot_grupo(group):
    return {
        'id': group.pk,
        'name': group.name,
        'permissions': list(group.permissions.order_by('codename').values_list('codename', flat=True)),
        'usuarios': list(group.user_set.order_by('username').values_list('username', flat=True)),
    }


class GrupoListView(AdminRequiredMixin, ListView):
    model = Group
    template_name = 'comunidad/registro_list.html'
    paginate_by = 12

    def get_queryset(self):
        qs = Group.objects.prefetch_related('permissions', 'user_set').order_by('name')
        query = self.request.GET.get('q', '').strip()
        if query:
            qs = qs.filter(name__icontains=query)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '')
        context['filas'] = [
            (obj.pk, obj.name, f'{obj.user_set.count()} usuario(s)', reverse('web:grupos_detail', args=[obj.pk]))
            for obj in context['object_list']
        ]
        return context


class GrupoDetailView(AdminRequiredMixin, DetailView):
    model = Group
    template_name = 'comunidad/registro_detail.html'

    def get_queryset(self):
        return Group.objects.prefetch_related('permissions__content_type', 'user_set')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        perms = [f'{p.content_type.app_label}.{p.codename}' for p in self.object.permissions.all()]
        users = [u.username for u in self.object.user_set.order_by('username')]
        context['campos'] = [
            ('Nombre del grupo', self.object.name),
            ('Grupo canónico del sistema', 'Sí' if self.object.name in GRUPOS_SISTEMA else 'No'),
            ('Cantidad de permisos', len(perms)),
            ('Permisos asignados', ', '.join(perms) if perms else '—'),
            ('Usuarios asignados', ', '.join(users) if users else '—'),
        ]
        return context


class GrupoCreateView(AdminRequiredMixin, CreateView):
    accion = 'crear'
    model = Group
    form_class = GrupoForm
    template_name = 'comunidad/registro_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        with transaction.atomic():
            self.object = form.save()
            audit(self.object, self.request.user, 'crear', {}, _snapshot_grupo(self.object))
        messages.success(self.request, 'Grupo creado correctamente.')
        return HttpResponseRedirect(reverse('web:grupos_detail', args=[self.object.pk]))


class GrupoUpdateView(AdminRequiredMixin, UpdateView):
    accion = 'editar'
    queryset = Group.objects.all()
    form_class = GrupoForm
    template_name = 'comunidad/registro_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        with transaction.atomic():
            before = _snapshot_grupo(self.get_object())
            self.object = form.save()
            audit(self.object, self.request.user, 'modificar', before, _snapshot_grupo(self.object))
        messages.success(self.request, 'Grupo actualizado correctamente.')
        return HttpResponseRedirect(reverse('web:grupos_detail', args=[self.object.pk]))


class GrupoDeleteView(AdminRequiredMixin, DeleteView):
    accion = 'eliminar'
    queryset = Group.objects.exclude(name__in=GRUPOS_SISTEMA)
    template_name = 'comunidad/registro_confirm_delete.html'
    success_url = reverse_lazy('web:grupos_list')

    def form_valid(self, form):
        obj = self.get_object()
        with transaction.atomic():
            before = _snapshot_grupo(obj)
            audit(obj, self.request.user, 'eliminar', before, {})
            obj.delete()
        messages.success(self.request, 'Grupo eliminado correctamente.')
        return HttpResponseRedirect(self.success_url)


# ══════════════════════════════════════════════════════════════
#  VISTAS CRUD DE ENTIDADES OPERATIVAS
# ══════════════════════════════════════════════════════════════

class OrganizacionListView(ListaView):
    entidad = 'organizaciones'


class OrganizacionDetailView(DetalleView):
    entidad = 'organizaciones'


class OrganizacionCreateView(CrearView):
    entidad = 'organizaciones'


class OrganizacionUpdateView(EditarView):
    entidad = 'organizaciones'


class OrganizacionDeleteView(EliminarView):
    entidad = 'organizaciones'


class PerfilListView(ListaView):
    entidad = 'perfiles'


class PerfilDetailView(DetalleView):
    entidad = 'perfiles'


class PerfilCreateView(CrearView):
    entidad = 'perfiles'


class PerfilUpdateView(EditarView):
    entidad = 'perfiles'


class PerfilDeleteView(EliminarView):
    entidad = 'perfiles'


class CategoriaListView(ListaView):
    entidad = 'categorias'


class CategoriaDetailView(DetalleView):
    entidad = 'categorias'


class CategoriaCreateView(CrearView):
    entidad = 'categorias'


class CategoriaUpdateView(EditarView):
    entidad = 'categorias'


class CategoriaDeleteView(EliminarView):
    entidad = 'categorias'


class UbicacionListView(ListaView):
    entidad = 'ubicaciones'


class UbicacionDetailView(DetalleView):
    entidad = 'ubicaciones'


class UbicacionCreateView(CrearView):
    entidad = 'ubicaciones'


class UbicacionUpdateView(EditarView):
    entidad = 'ubicaciones'


class UbicacionDeleteView(EliminarView):
    entidad = 'ubicaciones'


class ActividadListView(ListaView):
    entidad = 'actividades'


class ActividadDetailView(DetalleView):
    entidad = 'actividades'


class ActividadCreateView(CrearView):
    entidad = 'actividades'


class ActividadUpdateView(EditarView):
    entidad = 'actividades'


class ActividadDeleteView(EliminarView):
    entidad = 'actividades'


class InscripcionListView(ListaView):
    entidad = 'inscripciones'


class InscripcionDetailView(DetalleView):
    entidad = 'inscripciones'


class InscripcionCreateView(CrearView):
    entidad = 'inscripciones'


class InscripcionUpdateView(EditarView):
    entidad = 'inscripciones'


class InscripcionDeleteView(EliminarView):
    entidad = 'inscripciones'


class AsistenciaListView(ListaView):
    entidad = 'asistencias'


class AsistenciaDetailView(DetalleView):
    entidad = 'asistencias'


class AsistenciaCreateView(CrearView):
    entidad = 'asistencias'


class AsistenciaUpdateView(EditarView):
    entidad = 'asistencias'


class AsistenciaDeleteView(EliminarView):
    entidad = 'asistencias'


class RecursoListView(ListaView):
    entidad = 'recursos'


class RecursoDetailView(DetalleView):
    entidad = 'recursos'


class RecursoCreateView(CrearView):
    entidad = 'recursos'


class RecursoUpdateView(EditarView):
    entidad = 'recursos'


class RecursoDeleteView(EliminarView):
    entidad = 'recursos'


class AsignacionRecursoListView(ListaView):
    entidad = 'asignaciones'


class AsignacionRecursoDetailView(DetalleView):
    entidad = 'asignaciones'


class AsignacionRecursoCreateView(CrearView):
    entidad = 'asignaciones'


class AsignacionRecursoUpdateView(EditarView):
    entidad = 'asignaciones'


class AsignacionRecursoDeleteView(EliminarView):
    entidad = 'asignaciones'


class IncidenciaListView(ListaView):
    entidad = 'incidencias'


class IncidenciaDetailView(DetalleView):
    entidad = 'incidencias'


class IncidenciaCreateView(CrearView):
    entidad = 'incidencias'


class IncidenciaUpdateView(EditarView):
    entidad = 'incidencias'


class IncidenciaDeleteView(EliminarView):
    entidad = 'incidencias'
