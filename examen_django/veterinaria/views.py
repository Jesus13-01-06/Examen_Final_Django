# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpResponseForbidden
from django.db.models import Q

from .models import Usuario, Veterinario, Dueno, Animal, Intervencion
from .forms import RegistroVeterinarioForm, RegistroDuenoForm, IntervencionForm, BusquedaIntervencionForm


def login_usuario(request):
    if request.method == 'POST':
        formulario = AuthenticationForm(request, data=request.POST)

        if formulario.is_valid():
            usuario = formulario.get_user()
            login(request, usuario)
            return redirect('lista_intervenciones')
    else:
        formulario = AuthenticationForm()

    return render(request, 'veterinaria/login.html', {'formulario': formulario})


@login_required
def logout_usuario(request):
    logout(request)
    return redirect('login')


def registro_veterinario(request):
    if request.method == 'POST':
        formulario = RegistroVeterinarioForm(request.POST)

        if formulario.is_valid():
            formulario.save()
            return redirect('login')
    else:
        formulario = RegistroVeterinarioForm()

    return render(request, 'veterinaria/registro.html', {
        'formulario': formulario,
        'titulo': 'Registro de veterinario'
    })


def registro_dueno(request):
    if request.method == 'POST':
        formulario = RegistroDuenoForm(request.POST)

        if formulario.is_valid():
            formulario.save()
            return redirect('login')
    else:
        formulario = RegistroDuenoForm()

    return render(request, 'veterinaria/registro.html', {
        'formulario': formulario,
        'titulo': 'Registro de dueño'
    })


@login_required
def lista_intervenciones(request):
    intervenciones = Intervencion.objects.select_related(
        'tratamiento',
        'veterinario_responsable',
        'veterinario_responsable__usuario'
    ).prefetch_related(
        'animales',
        'animales__dueno',
        'animales__dueno__usuario'
    )

    if request.user.rol == Usuario.VETERINARIO:
        veterinario = get_object_or_404(Veterinario, usuario=request.user)
        intervenciones = intervenciones.filter(veterinario_responsable=veterinario)

    elif request.user.rol == Usuario.DUENO:
        dueno = get_object_or_404(Dueno, usuario=request.user)
        intervenciones = intervenciones.filter(animales__dueno=dueno)

    else:
        intervenciones = Intervencion.objects.none()

    return render(request, 'veterinaria/lista_intervenciones.html', {
        'intervenciones': intervenciones.distinct()
    })


@login_required
def mis_animales(request):
    if request.user.rol != Usuario.DUENO:
        return HttpResponseForbidden('Solo los dueños pueden ver sus animales.')

    dueno = get_object_or_404(Dueno, usuario=request.user)
    animales = Animal.objects.filter(dueno=dueno)

    return render(request, 'veterinaria/mis_animales.html', {
        'animales': animales
    })


@login_required
@permission_required('veterinaria.add_intervencion', login_url='login')
def crear_intervencion(request):
    if not hasattr(request.user, 'veterinario'):
        return HttpResponseForbidden('Solo los veterinarios pueden crear intervenciones.')

    veterinario = request.user.veterinario

    if request.method == 'POST':
        formulario = IntervencionForm(request.POST)

        if formulario.is_valid():
            intervencion = formulario.save(commit=False)
            intervencion.veterinario_responsable = veterinario
            intervencion.save()
            formulario.save_m2m()
            return redirect('lista_intervenciones')
    else:
        formulario = IntervencionForm()

    return render(request, 'veterinaria/intervencion_form.html', {
        'formulario': formulario,
        'titulo': 'Crear intervención'
    })


@login_required
def busqueda_avanzada(request):
    intervenciones = Intervencion.objects.select_related(
        'tratamiento',
        'veterinario_responsable',
        'veterinario_responsable__usuario'
    ).prefetch_related('animales')

    if request.user.rol == Usuario.VETERINARIO:
        veterinario = get_object_or_404(Veterinario, usuario=request.user)
        intervenciones = intervenciones.filter(veterinario_responsable=veterinario)

    elif request.user.rol == Usuario.DUENO:
        dueno = get_object_or_404(Dueno, usuario=request.user)
        intervenciones = intervenciones.filter(animales__dueno=dueno)

    else:
        intervenciones = Intervencion.objects.none()

    formulario = BusquedaIntervencionForm(request.GET or None)

    if formulario.is_valid():
        texto = formulario.cleaned_data.get('texto')
        fecha_desde = formulario.cleaned_data.get('fecha_desde')
        fecha_hasta = formulario.cleaned_data.get('fecha_hasta')
        nivel_mayor = formulario.cleaned_data.get('nivel_mayor')
        animales = formulario.cleaned_data.get('animales')
        no_completadas = formulario.cleaned_data.get('no_completadas')

        if texto:
            intervenciones = intervenciones.filter(
                Q(nombre__icontains=texto) | Q(descripcion__icontains=texto)
            )

        if fecha_desde:
            intervenciones = intervenciones.filter(fecha_programada__gte=fecha_desde)

        if fecha_hasta:
            intervenciones = intervenciones.filter(fecha_programada__lte=fecha_hasta)

        if nivel_mayor is not None:
            intervenciones = intervenciones.filter(nivel_riesgo__gt=nivel_mayor)

        if animales:
            intervenciones = intervenciones.filter(animales__in=animales)

        if no_completadas:
            intervenciones = intervenciones.filter(completada=False)

    return render(request, 'veterinaria/busqueda_avanzada.html', {
        'formulario': formulario,
        'intervenciones': intervenciones.distinct()
    })


@login_required
@permission_required('veterinaria.change_intervencion', login_url='login')
def editar_intervencion(request, intervencion_id):
    intervencion = get_object_or_404(Intervencion, id=intervencion_id)

    if not hasattr(request.user, 'veterinario'):
        return HttpResponseForbidden('Solo los veterinarios pueden editar.')

    if intervencion.veterinario_responsable != request.user.veterinario:
        return HttpResponseForbidden('No puedes editar una intervención que no has creado.')

    if request.method == 'POST':
        formulario = IntervencionForm(
            request.POST,
            instance=intervencion,
            es_edicion=True
        )

        if formulario.is_valid():
            formulario.save()
            return redirect('lista_intervenciones')
    else:
        formulario = IntervencionForm(
            instance=intervencion,
            es_edicion=True
        )

    return render(request, 'veterinaria/intervencion_form.html', {
        'formulario': formulario,
        'titulo': 'Editar intervención'
    })


@login_required
@permission_required('veterinaria.delete_intervencion', login_url='login')
def eliminar_intervencion(request, intervencion_id):
    intervencion = get_object_or_404(Intervencion, id=intervencion_id)

    if not hasattr(request.user, 'veterinario'):
        return HttpResponseForbidden('Solo los veterinarios pueden eliminar.')

    if intervencion.veterinario_responsable != request.user.veterinario:
        return HttpResponseForbidden('No puedes eliminar una intervención que no has creado.')

    if request.method == 'POST':
        intervencion.delete()
        return redirect('lista_intervenciones')

    return render(request, 'veterinaria/confirmar_eliminar.html', {
        'intervencion': intervencion
    })
