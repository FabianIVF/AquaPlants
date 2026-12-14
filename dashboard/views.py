import csv
from datetime import timedelta
import uuid

from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from telemetria.models import AlertaGenerada, Instalacion, Invernadero, Medicion, Planta, ReglaAlerta, Sensor
from .analytics import ESTADO_META, resumen_planta, resumen_sensores
from .forms import InstalacionForm, InvernaderoForm, PlantaForm, ReglaAlertaForm, UsuarioForm


# ============================================================
# HELPERS DE AUTORIZACIÓN Y ANALÍTICA COMPARTIDA
# ============================================================

def _es_admin(user):
    return user.is_superuser or user.groups.filter(name='Administrador').exists()


def _requiere_admin(user):
    if not (_es_admin(user) or user.has_perm('auth.view_user')):
        raise PermissionDenied


def _uuid_valido(valor):
    try:
        uuid.UUID(str(valor))
        return True
    except (ValueError, TypeError, AttributeError):
        return False


def _next_seguro(request, default='lista_alertas'):
    destino = request.POST.get('next') or request.GET.get('next')
    if destino and url_has_allowed_host_and_scheme(
        destino,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return destino
    return default


def _es_usuario_protegido(actor, objetivo):
    """Impide que no-superusuarios alteren superusuarios o que el CRUD web rompa la cuenta IoT."""
    if objetivo.is_superuser and not actor.is_superuser:
        return True
    if objetivo.groups.filter(name='Dispositivo IoT').exists():
        return True
    return False


def _instalaciones_autorizadas(user):
    qs = Instalacion.objects.select_related('invernadero').all().order_by('-fecha_creacion')
    if _es_admin(user):
        return qs
    return qs.filter(encargados=user)


def _construir_tarjeta_instalacion(inst):
    sensores_amb = inst.sensores.filter(activo=True, planta__isnull=True)
    resumen_amb = resumen_sensores(sensores_amb)
    plantas = list(inst.plantas.filter(activa=True))

    riesgo_inst = 0
    for p in plantas:
        res_p = resumen_planta(p)
        if res_p['estado'] in ('atencion', 'critico'):
            riesgo_inst += 1

    alertas_inst = AlertaGenerada.objects.filter(
        regla__sensor__instalacion=inst, leida=False
    ).count()

    return {
        'instalacion': inst,
        'resumen': resumen_amb,
        'num_plantas': len(plantas),
        'plantas_riesgo': riesgo_inst,
        'num_alertas': alertas_inst,
    }


def _ordenar_tarjetas(tarjetas):
    prioridad = {'critico': 0, 'atencion': 1, 'optimo': 2, 'sin_datos': 3}
    tarjetas.sort(key=lambda t: (
        prioridad.get(t['resumen']['estado'], 9),
        -t['num_alertas'],
        t['instalacion'].nombre,
    ))
    return tarjetas


def _estado_agregado_grupo(tarjetas):
    niveles = {'sin_datos': 0, 'optimo': 1, 'atencion': 2, 'critico': 3}
    inverso = {0: 'sin_datos', 1: 'optimo', 2: 'atencion', 3: 'critico'}
    peor = 0
    for t in tarjetas:
        peor = max(peor, niveles.get(t['resumen']['estado'], 0))
        if t['plantas_riesgo'] > 0 and peor < 2:
            peor = 2
    estado = inverso[peor]
    label, css = ESTADO_META[estado]
    return estado, label, css


def _obtener_instalacion_autorizada(user, instalacion_id):
    if not _uuid_valido(instalacion_id):
        raise Http404("Instalación no encontrada.")
    instalacion = get_object_or_404(Instalacion, pk=instalacion_id)
    if not _es_admin(user) and not instalacion.encargados.filter(pk=user.pk).exists():
        raise PermissionDenied
    return instalacion


def _construir_payload_live(sensores, nombre_objetivo):
    """Construye el JSON en vivo compartido por el panel de instalación y el de planta."""
    sensores_list = list(sensores)
    datos_sensores = {}
    for sensor in sensores_list:
        mediciones_qs = list(
            Medicion.objects
            .filter(sensor=sensor)
            .order_by('-timestamp')
            .values('valor', 'timestamp', 'estado_conexion')[:20]
        )
        mediciones_qs.reverse()

        datos_sensores[sensor.tipo] = {
            "id": str(sensor.id),
            "mediciones": [
                {
                    "valor": float(m["valor"]),
                    "timestamp": timezone.localtime(m["timestamp"]).strftime("%H:%M:%S"),
                    "timestamp_iso": timezone.localtime(m["timestamp"]).isoformat(),
                    "estado_conexion": m["estado_conexion"],
                }
                for m in mediciones_qs
            ],
        }

    alertas_base = AlertaGenerada.objects.filter(regla__sensor__in=sensores_list, leida=False)
    total_alertas = alertas_base.count()
    alertas_qs = alertas_base.order_by('-fecha_generacion')[:8].values('mensaje', 'fecha_generacion', 'leida')
    alertas = [
        {
            "mensaje": a["mensaje"],
            "hora": timezone.localtime(a["fecha_generacion"]).strftime("%H:%M:%S"),
            "leida": a["leida"],
        }
        for a in alertas_qs
    ]

    resumen = resumen_sensores(sensores_list)
    return {
        "instalacion": nombre_objetivo,
        "sensores": datos_sensores,
        "alertas": alertas,
        "num_alertas": total_alertas,
        "resumen": {
            "estado": resumen["estado"],
            "estado_label": resumen["estado_label"],
            "estado_css": resumen["estado_css"],
            "porcentaje_en_rango": resumen["porcentaje_en_rango"],
            "tendencia": resumen["tendencia"],
            "recomendaciones": resumen["recomendaciones"],
        },
    }


# ============================================================
# AUTENTICACIÓN E INICIO
# ============================================================

def user_login(request):
    if request.user.is_authenticated:
        return redirect('inicio_dashboard')

    next_url = _next_seguro(request, '')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user is not None:
                login(request, user)
                return redirect(next_url or 'inicio_dashboard')
    else:
        form = AuthenticationForm()

    return render(request, 'dashboard/login.html', {'form': form, 'next': next_url})


@login_required(login_url='login')
def inicio_dashboard(request):
    instalaciones = list(_instalaciones_autorizadas(request.user))
    cantidad_alertas = AlertaGenerada.objects.filter(
        regla__sensor__instalacion__in=instalaciones, leida=False
    ).count()

    tarjetas_todas = [_construir_tarjeta_instalacion(inst) for inst in instalaciones]
    total_plantas = sum(t['num_plantas'] for t in tarjetas_todas)
    plantas_en_riesgo = sum(t['plantas_riesgo'] for t in tarjetas_todas)

    por_invernadero = {}
    tarjetas_sin_invernadero = []
    for t in tarjetas_todas:
        inv_id = t['instalacion'].invernadero_id
        if inv_id:
            por_invernadero.setdefault(inv_id, []).append(t)
        else:
            tarjetas_sin_invernadero.append(t)
    _ordenar_tarjetas(tarjetas_sin_invernadero)

    if _es_admin(request.user):
        invernaderos_visibles = list(Invernadero.objects.all().order_by('nombre'))
    else:
        invernaderos_visibles = list(
            Invernadero.objects.filter(id__in=por_invernadero.keys()).order_by('nombre')
        )

    grupos_invernaderos = []
    for inv in invernaderos_visibles:
        tarjetas_inv = _ordenar_tarjetas(por_invernadero.get(inv.pk, []))
        estado, estado_label, estado_css = _estado_agregado_grupo(tarjetas_inv)
        grupos_invernaderos.append({
            'invernadero': inv,
            'tarjetas': tarjetas_inv,
            'num_torres': len(tarjetas_inv),
            'num_plantas': sum(t['num_plantas'] for t in tarjetas_inv),
            'plantas_riesgo': sum(t['plantas_riesgo'] for t in tarjetas_inv),
            'num_alertas': sum(t['num_alertas'] for t in tarjetas_inv),
            'estado': estado,
            'estado_label': estado_label,
            'estado_css': estado_css,
        })

    filtro_inv = request.GET.get('invernadero', '')
    grupos_filtrados = grupos_invernaderos
    sin_inv_filtrado = tarjetas_sin_invernadero
    if filtro_inv == 'sin_asignar':
        grupos_filtrados = []
    elif filtro_inv:
        grupos_filtrados = [g for g in grupos_invernaderos if str(g['invernadero'].pk) == filtro_inv]
        sin_inv_filtrado = []

    contexto = {
        'instalaciones': instalaciones,
        'tarjetas': tarjetas_todas,
        'grupos_invernaderos': grupos_filtrados,
        'grupos_sidebar': grupos_invernaderos,
        'tarjetas_sin_invernadero': sin_inv_filtrado,
        'invernaderos_filtro': invernaderos_visibles,
        'num_sin_asignar': len(tarjetas_sin_invernadero),
        'tiene_sin_asignar': len(tarjetas_sin_invernadero) > 0,
        'filtro_inv': filtro_inv,
        'total_invernaderos': len(invernaderos_visibles),
        'total_instalaciones': len(instalaciones),
        'total_plantas': total_plantas,
        'plantas_en_riesgo': plantas_en_riesgo,
        'usuario': request.user,
        'es_admin': _es_admin(request.user),
        'num_alertas': cantidad_alertas,
    }
    return render(request, 'dashboard/inicio.html', contexto)


@login_required(login_url='login')
def detalle_instalacion(request, instalacion_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    sensores = list(Sensor.objects.filter(instalacion=instalacion, activo=True, planta__isnull=True))
    reglas = ReglaAlerta.objects.filter(sensor__instalacion=instalacion).select_related('sensor', 'sensor__planta')
    resumen = resumen_sensores(sensores)
    plantas = list(instalacion.plantas.filter(activa=True)[:6])
    num_plantas = instalacion.plantas.count()
    alertas_qs = (
        AlertaGenerada.objects
        .filter(regla__sensor__instalacion=instalacion, leida=False)
        .select_related('regla__sensor')
        .order_by('-fecha_generacion')
    )
    total_alertas_activas = alertas_qs.count()
    alertas_activas = list(alertas_qs[:8])

    contexto = {
        'instalacion': instalacion,
        'sensores': sensores,
        'reglas': reglas,
        'resumen': resumen,
        'plantas_destacadas': plantas,
        'num_plantas': num_plantas,
        'alertas_activas': alertas_activas,
        'total_alertas_activas': total_alertas_activas,
        'tab_activa': 'panel',
        'usuario': request.user,
    }
    return render(request, 'dashboard/detalle.html', contexto)


# ============================================================
# CRUD: INVERNADEROS (Protegido por permisos RBAC)
# ============================================================

@login_required(login_url='login')
@permission_required('telemetria.add_invernadero', raise_exception=True)
def crear_invernadero(request):
    if request.method == 'POST':
        form = InvernaderoForm(request.POST)
        if form.is_valid():
            nuevo = form.save()
            messages.success(request, f'Invernadero "{nuevo.nombre}" creado correctamente.')
            return redirect('inicio_dashboard')
    else:
        form = InvernaderoForm()

    contexto = {
        'form': form,
        'titulo': 'Nuevo Invernadero',
        'descripcion': 'Registra una nave o invernadero para agrupar visualmente sus macetas verticales.',
        'volver_url': reverse('inicio_dashboard'),
    }
    return render(request, 'dashboard/formulario.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.change_invernadero', raise_exception=True)
def editar_invernadero(request, invernadero_id):
    invernadero = get_object_or_404(Invernadero, pk=invernadero_id)
    if request.method == 'POST':
        form = InvernaderoForm(request.POST, instance=invernadero)
        if form.is_valid():
            form.save()
            messages.success(request, f'Invernadero "{invernadero.nombre}" actualizado.')
            return redirect('inicio_dashboard')
    else:
        form = InvernaderoForm(instance=invernadero)

    contexto = {
        'form': form,
        'titulo': f'Editar Invernadero: {invernadero.nombre}',
        'descripcion': 'Actualiza el nombre, sector o estado operativo del invernadero.',
        'volver_url': reverse('inicio_dashboard'),
    }
    return render(request, 'dashboard/formulario.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.delete_invernadero', raise_exception=True)
def eliminar_invernadero(request, invernadero_id):
    invernadero = get_object_or_404(Invernadero, pk=invernadero_id)
    if request.method == 'POST':
        nombre = invernadero.nombre
        invernadero.delete()
        messages.success(
            request,
            f'Invernadero "{nombre}" eliminado. Sus torres pasaron a estar sin invernadero asignado.',
        )
        return redirect('inicio_dashboard')

    contexto = {
        'elemento': f'el invernadero "{invernadero.nombre}" (sus torres se conservarán independientes)',
        'volver_url': reverse('inicio_dashboard'),
    }
    return render(request, 'dashboard/confirmar_eliminar.html', contexto)


# ============================================================
# CRUD: INSTALACIONES / TORRES (Protegido por permisos RBAC)
# ============================================================

@login_required(login_url='login')
@permission_required('telemetria.add_instalacion', raise_exception=True)
def crear_instalacion(request):
    if request.method == 'POST':
        form = InstalacionForm(request.POST)
        if form.is_valid():
            nueva = form.save()
            messages.success(request, f'Instalación "{nueva.nombre}" creada exitosamente y variables configuradas.')
            return redirect('inicio_dashboard')
    else:
        inv_pre = request.GET.get('invernadero')
        initial = {'invernadero': inv_pre} if inv_pre and _uuid_valido(inv_pre) else None
        form = InstalacionForm(initial=initial)

    contexto = {
        'form': form,
        'titulo': 'Nueva Torre / Maceta Vertical',
        'descripcion': 'Registra una maceta o torre hidropónica y asígnala a un invernadero.',
        'volver_url': reverse('inicio_dashboard'),
    }
    return render(request, 'dashboard/formulario.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.change_instalacion', raise_exception=True)
def editar_instalacion(request, instalacion_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    if request.method == 'POST':
        form = InstalacionForm(request.POST, instance=instalacion)
        if form.is_valid():
            form.save()
            messages.success(request, f'Instalación "{instalacion.nombre}" actualizada con éxito.')
            return redirect('detalle_instalacion', instalacion_id=instalacion.pk)
    else:
        form = InstalacionForm(instance=instalacion)

    contexto = {
        'form': form,
        'instalacion': instalacion,
        'tab_activa': 'configuracion',
        'titulo': f'Configuración: {instalacion.nombre}',
        'descripcion': 'Actualiza los datos del sistema y selecciona qué sensores ambientales deseas vigilar.',
        'volver_url': reverse('detalle_instalacion', kwargs={'instalacion_id': instalacion.pk}),
    }
    return render(request, 'dashboard/instalacion_config.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.delete_instalacion', raise_exception=True)
def eliminar_instalacion(request, instalacion_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    if request.method == 'POST':
        nombre = instalacion.nombre
        instalacion.delete()
        messages.success(request, f'Instalación "{nombre}" eliminada correctamente.')
        return redirect('inicio_dashboard')

    contexto = {
        'elemento': f'la instalación "{instalacion.nombre}" y todos sus sensores y plantas vinculados',
        'volver_url': reverse('inicio_dashboard'),
    }
    return render(request, 'dashboard/confirmar_eliminar.html', contexto)


# ============================================================
# PLANTAS POR INSTALACIÓN (CRUD + Panel en vivo individual)
# ============================================================

@login_required(login_url='login')
def lista_plantas(request, instalacion_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    plantas = Planta.objects.filter(instalacion=instalacion)

    prioridad_estado = {'critico': 0, 'atencion': 1, 'optimo': 2, 'sin_datos': 3}
    fichas = []
    num_riesgo = 0
    num_optimas = 0
    num_precosecha = 0
    for planta in plantas:
        sensores_propios = planta.sensores.filter(activo=True)
        resumen = resumen_planta(planta)
        if resumen['estado'] in ('critico', 'atencion'):
            num_riesgo += 1
        elif resumen['estado'] == 'optimo':
            num_optimas += 1
        if planta.lista_para_cosechar or resumen.get('pre_cosecha'):
            num_precosecha += 1
        fichas.append({
            'planta': planta,
            'resumen': resumen,
            'num_sensores': sensores_propios.count(),
        })

    fichas.sort(key=lambda item: (
        prioridad_estado.get(item['resumen']['estado'], 9),
        item['resumen']['porcentaje_en_rango'] if item['resumen']['porcentaje_en_rango'] is not None else 101,
        item['planta'].dias_para_cosecha,
        item['planta'].codigo,
    ))

    contexto = {
        'instalacion': instalacion,
        'fichas': fichas,
        'num_riesgo': num_riesgo,
        'num_optimas': num_optimas,
        'num_precosecha': num_precosecha,
        'tab_activa': 'plantas',
        'usuario': request.user,
    }
    return render(request, 'dashboard/plantas_lista.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.add_planta', raise_exception=True)
def crear_planta(request, instalacion_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    if request.method == 'POST':
        form = PlantaForm(request.POST, instalacion=instalacion)
        if form.is_valid():
            planta = form.save()
            messages.success(request, f'Planta "{planta.codigo}" registrada con sus sensores propios.')
            return redirect('lista_plantas', instalacion_id=instalacion.pk)
    else:
        form = PlantaForm(instalacion=instalacion)

    contexto = {
        'form': form,
        'instalacion': instalacion,
        'tab_activa': 'plantas',
        'titulo': f'Nueva Planta — {instalacion.nombre}',
        'descripcion': 'Registra una planta individual y selecciona los sensores dedicados para su monitoreo.',
        'volver_url': reverse('lista_plantas', kwargs={'instalacion_id': instalacion.pk}),
    }
    return render(request, 'dashboard/formulario.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.change_planta', raise_exception=True)
def editar_planta(request, instalacion_id, planta_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    planta = get_object_or_404(Planta, pk=planta_id, instalacion=instalacion)
    if request.method == 'POST':
        form = PlantaForm(request.POST, instance=planta, instalacion=instalacion)
        if form.is_valid():
            form.save()
            messages.success(request, f'Planta "{planta.codigo}" actualizada correctamente.')
            return redirect('detalle_planta', instalacion_id=instalacion.pk, planta_id=planta.pk)
    else:
        form = PlantaForm(instance=planta, instalacion=instalacion)

    contexto = {
        'form': form,
        'instalacion': instalacion,
        'tab_activa': 'plantas',
        'titulo': f'Editar Planta: {planta.codigo}',
        'descripcion': 'Actualiza la etapa de crecimiento, posición o sensores propios de esta planta.',
        'volver_url': reverse('detalle_planta', kwargs={'instalacion_id': instalacion.pk, 'planta_id': planta.pk}),
    }
    return render(request, 'dashboard/formulario.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.delete_planta', raise_exception=True)
def eliminar_planta(request, instalacion_id, planta_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    planta = get_object_or_404(Planta, pk=planta_id, instalacion=instalacion)
    if request.method == 'POST':
        codigo = planta.codigo
        planta.delete()
        messages.success(request, f'Planta "{codigo}" eliminada del monitoreo.')
        return redirect('lista_plantas', instalacion_id=instalacion.pk)

    contexto = {
        'elemento': f'la planta "{planta.codigo}" ({planta.especie}) y sus sensores vinculados',
        'volver_url': reverse('lista_plantas', kwargs={'instalacion_id': instalacion.pk}),
    }
    return render(request, 'dashboard/confirmar_eliminar.html', contexto)


def _sensores_efectivos_planta(planta):
    """Retorna los sensores propios de la planta o, en su defecto, los compartidos de su instalación."""
    propios = list(planta.sensores.filter(activo=True))
    if propios:
        return propios
    return list(planta.instalacion.sensores.filter(activo=True, planta__isnull=True))


@login_required(login_url='login')
def detalle_planta(request, instalacion_id, planta_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    planta = get_object_or_404(Planta, pk=planta_id, instalacion=instalacion)
    sensores = _sensores_efectivos_planta(planta)
    resumen = resumen_planta(planta)
    reglas = ReglaAlerta.objects.filter(sensor__in=sensores).select_related('sensor')

    contexto = {
        'instalacion': instalacion,
        'planta': planta,
        'sensores': sensores,
        'resumen': resumen,
        'reglas': reglas,
        'tab_activa': 'plantas',
        'usuario': request.user,
    }
    return render(request, 'dashboard/planta_detalle.html', contexto)


@login_required(login_url='login')
def api_planta_live(request, instalacion_id, planta_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    planta = get_object_or_404(Planta, pk=planta_id, instalacion=instalacion)
    sensores = _sensores_efectivos_planta(planta)
    payload = _construir_payload_live(sensores, f"{instalacion.nombre} · {planta.codigo}")
    res_p = resumen_planta(planta)
    payload['resumen'].update({
        'estado': res_p['estado'],
        'estado_label': res_p['estado_label'],
        'estado_css': res_p['estado_css'],
        'porcentaje_en_rango': res_p['porcentaje_en_rango'],
        'tendencia': res_p['tendencia'],
        'recomendaciones': res_p['recomendaciones'],
        'origen_datos': res_p['origen_datos'],
        'origen_label': res_p['origen_label'],
    })
    return JsonResponse(payload)


# ============================================================
# CRUD: REGLAS DE ALERTA (Protegido por permisos RBAC)
# ============================================================

@login_required(login_url='login')
@permission_required('telemetria.add_reglaalerta', raise_exception=True)
def crear_regla(request, instalacion_id):
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    if request.method == 'POST':
        form = ReglaAlertaForm(request.POST, instalacion=instalacion)
        if form.is_valid():
            regla = form.save()
            messages.success(request, f'Regla de alerta creada para el sensor {regla.sensor.tipo}.')
            return redirect('detalle_instalacion', instalacion_id=instalacion.pk)
    else:
        form = ReglaAlertaForm(instalacion=instalacion)

    contexto = {
        'form': form,
        'instalacion': instalacion,
        'tab_activa': 'reglas',
        'titulo': f'Configurar Regla de Alerta — {instalacion.nombre}',
        'descripcion': 'Establece límites para disparo automático de alertas (Rojas para excesos, Azules para caídas).',
        'volver_url': reverse('detalle_instalacion', kwargs={'instalacion_id': instalacion.pk}),
    }
    return render(request, 'dashboard/formulario.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.change_reglaalerta', raise_exception=True)
def editar_regla(request, regla_id):
    regla = get_object_or_404(ReglaAlerta, pk=regla_id)
    instalacion = _obtener_instalacion_autorizada(request.user, regla.sensor.instalacion_id)
    if request.method == 'POST':
        form = ReglaAlertaForm(request.POST, instance=regla, instalacion=instalacion)
        if form.is_valid():
            form.save()
            messages.success(request, f'Regla de alerta actualizada para {regla.sensor.tipo}.')
            return redirect('detalle_instalacion', instalacion_id=instalacion.pk)
    else:
        form = ReglaAlertaForm(instance=regla, instalacion=instalacion)

    contexto = {
        'form': form,
        'instalacion': instalacion,
        'tab_activa': 'reglas',
        'titulo': f'Editar Regla — {regla.sensor.tipo} ({instalacion.nombre})',
        'descripcion': 'Ajusta los umbrales de advertencia.',
        'volver_url': reverse('detalle_instalacion', kwargs={'instalacion_id': instalacion.pk}),
    }
    return render(request, 'dashboard/formulario.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.delete_reglaalerta', raise_exception=True)
def eliminar_regla(request, regla_id):
    regla = get_object_or_404(ReglaAlerta, pk=regla_id)
    instalacion = _obtener_instalacion_autorizada(request.user, regla.sensor.instalacion_id)
    if request.method == 'POST':
        sensor_tipo = regla.sensor.tipo
        regla.delete()
        messages.success(request, f'Regla de alerta para {sensor_tipo} eliminada.')
        return redirect('detalle_instalacion', instalacion_id=instalacion.pk)

    contexto = {
        'elemento': f'la regla de alerta para el sensor {regla.sensor.tipo}',
        'volver_url': reverse('detalle_instalacion', kwargs={'instalacion_id': instalacion.pk}),
    }
    return render(request, 'dashboard/confirmar_eliminar.html', contexto)


# ============================================================
# API LIVE TELEMETRY E HISTORIAL DE INSTALACIÓN
# ============================================================

@login_required(login_url='login')
def api_telemetria_live(request, instalacion_id):
    """
    Endpoint JSON que devuelve las últimas 20 mediciones por sensor ambiental,
    diagnóstico en vivo y las últimas 5 alertas no leídas de la instalación.
    """
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    sensores = Sensor.objects.filter(instalacion=instalacion, activo=True, planta__isnull=True)
    return JsonResponse(_construir_payload_live(sensores, instalacion.nombre))


@login_required(login_url='login')
def historial_instalacion(request, instalacion_id):
    """
    Vista de estados actuales (última medición por sensor) e histórico
    completo de las últimas 100 mediciones con filtro por tipo de sensor.
    """
    instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
    sensores = list(Sensor.objects.filter(instalacion=instalacion, activo=True).select_related('planta'))

    estados_actuales = []
    for sensor in sensores:
        ultima = Medicion.objects.filter(sensor=sensor).order_by('-timestamp').first()
        estados_actuales.append({
            'sensor': sensor,
            'ultima_medicion': ultima,
        })

    filtro_tipo = request.GET.get('sensor', '')
    mediciones_qs = Medicion.objects.filter(sensor__in=sensores).select_related('sensor', 'sensor__planta')
    if filtro_tipo:
        mediciones_qs = mediciones_qs.filter(sensor__tipo=filtro_tipo)
    historico = mediciones_qs.order_by('-timestamp')[:100]

    total_alertas = AlertaGenerada.objects.filter(regla__sensor__in=sensores).count()
    alertas_sin_leer = AlertaGenerada.objects.filter(regla__sensor__in=sensores, leida=False).count()
    tipos_sensor = sorted({s.tipo for s in sensores})

    contexto = {
        'instalacion': instalacion,
        'estados_actuales': estados_actuales,
        'historico': historico,
        'filtro_tipo': filtro_tipo,
        'tipos_sensor': tipos_sensor,
        'total_alertas': total_alertas,
        'alertas_sin_leer': alertas_sin_leer,
        'tab_activa': 'historial',
        'usuario': request.user,
    }
    return render(request, 'dashboard/historial.html', contexto)


# ============================================================
# CRUD: USUARIOS Y ASIGNACIÓN A INSTALACIONES (Solo Admin)
# ============================================================

@login_required(login_url='login')
def lista_usuarios(request):
    _requiere_admin(request.user)
    usuarios = User.objects.prefetch_related('groups', 'instalaciones_asignadas').order_by('username')

    filas = []
    num_admins = 0
    num_encargados = 0
    num_supervisores = 0
    num_activos = 0
    for u in usuarios:
        grupos = list(u.groups.all())
        rol = grupos[0].name if grupos else ('Superusuario' if u.is_superuser else 'Sin rol')
        if rol == 'Administrador' or u.is_superuser:
            num_admins += 1
        elif rol == 'Encargado de cultivo':
            num_encargados += 1
        elif rol == 'Supervisor':
            num_supervisores += 1
        if u.is_active:
            num_activos += 1
        es_iot = any(g.name == 'Dispositivo IoT' for g in grupos)
        filas.append({
            'obj': u,
            'rol': rol,
            'instalaciones': list(u.instalaciones_asignadas.all()),
            'protegido': (u.is_superuser and not request.user.is_superuser) or es_iot,
        })

    contexto = {
        'filas': filas,
        'es_admin': True,
        'total_usuarios': len(filas),
        'num_admins': num_admins,
        'num_encargados': num_encargados,
        'num_supervisores': num_supervisores,
        'num_activos': num_activos,
    }
    return render(request, 'dashboard/usuarios_lista.html', contexto)


@login_required(login_url='login')
def crear_usuario(request):
    _requiere_admin(request.user)
    if request.method == 'POST':
        form = UsuarioForm(request.POST)
        if form.is_valid():
            nuevo = form.save()
            messages.success(request, f'Usuario "{nuevo.username}" creado y asignado correctamente.')
            return redirect('lista_usuarios')
    else:
        form = UsuarioForm()

    contexto = {
        'form': form,
        'titulo': 'Nuevo Usuario',
        'descripcion': 'Crea una cuenta, asigna su rol de acceso y elige qué instalaciones podrá gestionar o ver.',
        'volver_url': reverse('lista_usuarios'),
    }
    return render(request, 'dashboard/formulario.html', contexto)


@login_required(login_url='login')
def editar_usuario(request, user_id):
    _requiere_admin(request.user)
    usuario_obj = get_object_or_404(User, pk=user_id)
    if _es_usuario_protegido(request.user, usuario_obj):
        raise PermissionDenied
    if request.method == 'POST':
        form = UsuarioForm(request.POST, instance=usuario_obj, editor=request.user)
        if form.is_valid():
            actualizado = form.save()
            if actualizado.pk == request.user.pk and form.cleaned_data.get('password'):
                update_session_auth_hash(request, actualizado)
            messages.success(request, f'Usuario "{usuario_obj.username}" actualizado con éxito.')
            return redirect('lista_usuarios')
    else:
        form = UsuarioForm(instance=usuario_obj, editor=request.user)

    contexto = {
        'form': form,
        'titulo': f'Editar Usuario: {usuario_obj.username}',
        'descripcion': 'Modifica el rol, las instalaciones asignadas o restablece la contraseña del usuario.',
        'volver_url': reverse('lista_usuarios'),
    }
    return render(request, 'dashboard/formulario.html', contexto)


@login_required(login_url='login')
def eliminar_usuario(request, user_id):
    _requiere_admin(request.user)
    usuario_obj = get_object_or_404(User, pk=user_id)
    if _es_usuario_protegido(request.user, usuario_obj):
        raise PermissionDenied
    if usuario_obj.pk == request.user.pk:
        messages.error(request, 'No puedes eliminar tu propia cuenta mientras tienes la sesión abierta.')
        return redirect('lista_usuarios')

    if request.method == 'POST':
        nombre = usuario_obj.username
        usuario_obj.delete()
        messages.success(request, f'Usuario "{nombre}" eliminado correctamente.')
        return redirect('lista_usuarios')

    contexto = {
        'elemento': f'al usuario "{usuario_obj.username}"',
        'volver_url': reverse('lista_usuarios'),
    }
    return render(request, 'dashboard/confirmar_eliminar.html', contexto)


# ============================================================
# CENTRO DE ALERTAS (Navegable, filtrable y gestionable)
# ============================================================

@login_required(login_url='login')
def lista_alertas(request, instalacion_id=None):
    instalacion = None
    instalaciones_disponibles = list(_instalaciones_autorizadas(request.user))

    if instalacion_id:
        instalacion = _obtener_instalacion_autorizada(request.user, instalacion_id)
        base_qs = AlertaGenerada.objects.filter(regla__sensor__instalacion=instalacion)
    else:
        base_qs = AlertaGenerada.objects.filter(regla__sensor__instalacion__in=instalaciones_disponibles)

    base_qs = base_qs.select_related(
        'regla__sensor__instalacion',
        'regla__sensor__instalacion__invernadero',
        'regla__sensor__planta',
        'medicion',
    )

    total_pendientes = base_qs.filter(leida=False).count()
    total_rojas = base_qs.filter(mensaje__icontains='ROJA').count()
    total_azules = base_qs.filter(mensaje__icontains='AZUL').count()
    total_leidas = base_qs.filter(leida=True).count()

    filtro_estado = request.GET.get('estado', '')
    filtro_severidad = request.GET.get('severidad', '')
    filtro_inst = request.GET.get('instalacion', '')
    vista_alertas = request.GET.get('vista', 'agrupada')
    busqueda = request.GET.get('q', '').strip()

    conteos_map = {}
    if not instalacion:
        for row in (
            base_qs.order_by()
            .values('regla__sensor__instalacion_id')
            .annotate(
                total=Count('id'),
                pendientes=Count('id', filter=Q(leida=False)),
                rojas=Count('id', filter=Q(mensaje__icontains='ROJA')),
                azules=Count('id', filter=Q(mensaje__icontains='AZUL')),
            )
        ):
            conteos_map[row['regla__sensor__instalacion_id']] = row

    torres_resumen = []
    for inst in instalaciones_disponibles:
        c = conteos_map.get(inst.pk, {})
        torres_resumen.append({
            'instalacion': inst,
            'total': c.get('total', 0),
            'pendientes': c.get('pendientes', 0),
            'rojas': c.get('rojas', 0),
            'azules': c.get('azules', 0),
        })
    torres_resumen.sort(key=lambda t: (-t['pendientes'], -t['total'], t['instalacion'].nombre.lower()))

    alertas_qs = base_qs
    if filtro_estado == 'pendientes':
        alertas_qs = alertas_qs.filter(leida=False)
    elif filtro_estado == 'leidas':
        alertas_qs = alertas_qs.filter(leida=True)

    if filtro_severidad == 'roja':
        alertas_qs = alertas_qs.filter(mensaje__icontains='ROJA')
    elif filtro_severidad == 'azul':
        alertas_qs = alertas_qs.filter(mensaje__icontains='AZUL')

    if not instalacion and filtro_inst:
        if _uuid_valido(filtro_inst):
            alertas_qs = alertas_qs.filter(regla__sensor__instalacion_id=filtro_inst)
        else:
            alertas_qs = alertas_qs.none()

    if busqueda:
        alertas_qs = alertas_qs.filter(
            Q(mensaje__icontains=busqueda)
            | Q(regla__sensor__tipo__icontains=busqueda)
            | Q(regla__sensor__planta__codigo__icontains=busqueda)
            | Q(regla__sensor__instalacion__nombre__icontains=busqueda)
        )

    alertas = list(alertas_qs.order_by('leida', '-fecha_generacion')[:100])

    grupos_map = {}
    for a in alertas:
        inst = a.regla.sensor.instalacion
        grupo = grupos_map.setdefault(inst.pk, {
            'instalacion': inst,
            'pendientes': 0,
            'rojas': 0,
            'azules': 0,
            'alertas': [],
        })
        grupo['alertas'].append(a)
        if not a.leida:
            grupo['pendientes'] += 1
        msg_up = a.mensaje.upper()
        if 'ROJA' in msg_up:
            grupo['rojas'] += 1
        elif 'AZUL' in msg_up:
            grupo['azules'] += 1

    grupos_alertas = sorted(
        grupos_map.values(),
        key=lambda g: (-g['pendientes'], -g['rojas'], g['instalacion'].nombre.lower()),
    )

    instalacion_filtrada = next(
        (i for i in instalaciones_disponibles if str(i.pk) == filtro_inst),
        None,
    )

    contexto = {
        'instalacion': instalacion,
        'instalacion_filtrada': instalacion_filtrada,
        'instalaciones_disponibles': instalaciones_disponibles,
        'torres_resumen': torres_resumen,
        'grupos_alertas': grupos_alertas,
        'alertas': alertas,
        'total_pendientes': total_pendientes,
        'total_rojas': total_rojas,
        'total_azules': total_azules,
        'total_leidas': total_leidas,
        'filtro_estado': filtro_estado,
        'filtro_severidad': filtro_severidad,
        'filtro_inst': filtro_inst,
        'vista_alertas': vista_alertas,
        'busqueda': busqueda,
        'tab_activa': 'alertas',
        'puede_gestionar': _es_admin(request.user) or request.user.has_perm('telemetria.change_alertagenerada'),
        'puede_eliminar': _es_admin(request.user) or request.user.has_perm('telemetria.delete_alertagenerada'),
    }
    return render(request, 'dashboard/alertas_lista.html', contexto)


@login_required(login_url='login')
@permission_required('telemetria.change_alertagenerada', raise_exception=True)
def toggle_alerta_leida(request, alerta_id):
    alerta = get_object_or_404(AlertaGenerada, pk=alerta_id)
    _obtener_instalacion_autorizada(request.user, alerta.regla.sensor.instalacion_id)
    if request.method == 'POST':
        alerta.leida = not alerta.leida
        alerta.save(update_fields=['leida'])
        estado_txt = 'leída' if alerta.leida else 'pendiente'
        messages.success(request, f'Alerta marcada como {estado_txt}.')
    return redirect(_next_seguro(request, 'lista_alertas'))


@login_required(login_url='login')
@permission_required('telemetria.change_alertagenerada', raise_exception=True)
def marcar_todas_alertas_leidas(request):
    if request.method == 'POST':
        instalacion_id = request.POST.get('instalacion_id')
        if instalacion_id:
            inst = _obtener_instalacion_autorizada(request.user, instalacion_id)
            qs = AlertaGenerada.objects.filter(regla__sensor__instalacion=inst, leida=False)
        else:
            instalaciones = _instalaciones_autorizadas(request.user)
            qs = AlertaGenerada.objects.filter(regla__sensor__instalacion__in=instalaciones, leida=False)
        cantidad = qs.update(leida=True)
        messages.success(request, f'{cantidad} alerta(s) marcadas como leídas.')
    return redirect(_next_seguro(request, 'lista_alertas'))


@login_required(login_url='login')
@permission_required('telemetria.delete_alertagenerada', raise_exception=True)
def eliminar_alerta(request, alerta_id):
    alerta = get_object_or_404(AlertaGenerada, pk=alerta_id)
    _obtener_instalacion_autorizada(request.user, alerta.regla.sensor.instalacion_id)
    if request.method == 'POST':
        alerta.delete()
        messages.success(request, 'Alerta eliminada del registro.')
    return redirect(_next_seguro(request, 'lista_alertas'))


# ============================================================
# INFORME DE GESTIÓN INTEGRADO (Generación, Visualización y CSV)
# ============================================================

PERIODOS_INFORME = {
    '24h': ('Últimas 24 horas', timedelta(hours=24)),
    '7d': ('Últimos 7 días', timedelta(days=7)),
    '30d': ('Últimos 30 días', timedelta(days=30)),
    'todo': ('Todo el histórico', None),
}


def _construir_datos_informe(request):
    """
    Calcula KPIs ejecutivos, desglose por invernadero/torre/planta e incidencias
    del período respetando estricto aislamiento RBAC por instalaciones autorizadas.
    """
    instalaciones_auth = list(_instalaciones_autorizadas(request.user))
    auth_ids = {str(i.pk) for i in instalaciones_auth}

    if _es_admin(request.user):
        invernaderos_auth = list(Invernadero.objects.all().order_by('nombre'))
    else:
        inv_ids = {i.invernadero_id for i in instalaciones_auth if i.invernadero_id}
        invernaderos_auth = list(Invernadero.objects.filter(id__in=inv_ids).order_by('nombre'))
    inv_auth_ids = {str(inv.pk) for inv in invernaderos_auth}

    periodo = request.GET.get('periodo', '7d')
    if periodo not in PERIODOS_INFORME:
        periodo = '7d'
    periodo_label, delta = PERIODOS_INFORME[periodo]
    desde = timezone.now() - delta if delta else None

    filtro_inv = request.GET.get('invernadero', '').strip()
    filtro_inst = request.GET.get('instalacion', '').strip()

    if filtro_inv and filtro_inv != 'sin_asignar' and filtro_inv not in inv_auth_ids:
        raise PermissionDenied
    if filtro_inst and filtro_inst not in auth_ids:
        raise PermissionDenied

    instalaciones = instalaciones_auth
    if filtro_inv == 'sin_asignar':
        instalaciones = [i for i in instalaciones if i.invernadero_id is None]
    elif filtro_inv:
        instalaciones = [i for i in instalaciones if str(i.invernadero_id) == filtro_inv]

    if filtro_inst:
        instalaciones = [i for i in instalaciones if str(i.pk) == filtro_inst]

    med_base = Medicion.objects.filter(sensor__instalacion__in=instalaciones)
    alerta_base = AlertaGenerada.objects.filter(regla__sensor__instalacion__in=instalaciones)
    if desde:
        med_base = med_base.filter(timestamp__gte=desde)
        alerta_base = alerta_base.filter(fecha_generacion__gte=desde)

    med_por_inst = {
        row['sensor__instalacion_id']: row
        for row in (
            med_base.order_by()
            .values('sensor__instalacion_id')
            .annotate(
                total=Count('id'),
                conectadas=Count('id', filter=Q(estado_conexion=True)),
                fallos=Count('id', filter=Q(estado_conexion=False)),
            )
        )
    }
    alertas_por_inst = {
        row['regla__sensor__instalacion_id']: row
        for row in (
            alerta_base.order_by()
            .values('regla__sensor__instalacion_id')
            .annotate(
                total=Count('id'),
                pendientes=Count('id', filter=Q(leida=False)),
                leidas=Count('id', filter=Q(leida=True)),
                rojas=Count('id', filter=Q(mensaje__icontains='ROJA')),
                azules=Count('id', filter=Q(mensaje__icontains='AZUL')),
            )
        )
    }

    filas_torres = []
    fichas_plantas = []
    recomendaciones_exec = []
    vistos_rec = set()
    porcentajes_rango = []
    conteo_estados = {'optimo': 0, 'atencion': 0, 'critico': 0, 'sin_datos': 0}

    total_sensores_activos = 0
    total_mediciones = 0
    total_conectadas = 0
    total_fallos = 0
    total_alertas = 0
    total_rojas = 0
    total_azules = 0
    total_leidas = 0
    total_pendientes = 0
    plantas_riesgo = 0
    plantas_cosecha = 0

    for inst in instalaciones:
        sensores_amb = list(inst.sensores.filter(activo=True, planta__isnull=True))
        sensores_tot = inst.sensores.filter(activo=True).count()
        total_sensores_activos += sensores_tot
        resumen = resumen_sensores(sensores_amb)
        conteo_estados[resumen['estado']] = conteo_estados.get(resumen['estado'], 0) + 1
        if resumen['porcentaje_en_rango'] is not None:
            porcentajes_rango.append(resumen['porcentaje_en_rango'])

        for rec in resumen['recomendaciones']:
            clave = f"{inst.nombre}: {rec}"
            if clave not in vistos_rec and resumen['estado'] in ('critico', 'atencion'):
                vistos_rec.add(clave)
                recomendaciones_exec.append({'origen': inst.nombre, 'estado': resumen['estado'], 'texto': rec})

        m_stats = med_por_inst.get(inst.pk, {})
        a_stats = alertas_por_inst.get(inst.pk, {})

        m_total = m_stats.get('total', 0)
        m_ok = m_stats.get('conectadas', 0)
        m_fail = m_stats.get('fallos', 0)
        disponibilidad = round((m_ok / m_total) * 100, 1) if m_total else None

        a_total = a_stats.get('total', 0)
        a_pend = a_stats.get('pendientes', 0)
        a_leid = a_stats.get('leidas', 0)
        a_roja = a_stats.get('rojas', 0)
        a_azul = a_stats.get('azules', 0)

        total_mediciones += m_total
        total_conectadas += m_ok
        total_fallos += m_fail
        total_alertas += a_total
        total_pendientes += a_pend
        total_leidas += a_leid
        total_rojas += a_roja
        total_azules += a_azul

        plantas_inst = list(inst.plantas.filter(activa=True))
        for planta in plantas_inst:
            res_p = resumen_planta(planta)
            if res_p['estado'] in ('critico', 'atencion'):
                plantas_riesgo += 1
            if planta.lista_para_cosechar or res_p.get('pre_cosecha'):
                plantas_cosecha += 1
            fichas_plantas.append({
                'planta': planta,
                'instalacion': inst,
                'resumen': res_p,
            })

        filas_torres.append({
            'instalacion': inst,
            'resumen': resumen,
            'num_sensores': sensores_tot,
            'num_plantas': len(plantas_inst),
            'mediciones': m_total,
            'fallos_conexion': m_fail,
            'disponibilidad': disponibilidad,
            'alertas_total': a_total,
            'alertas_pendientes': a_pend,
            'alertas_rojas': a_roja,
            'alertas_azules': a_azul,
        })

    prioridad = {'critico': 0, 'atencion': 1, 'optimo': 2, 'sin_datos': 3}
    filas_torres.sort(key=lambda r: (
        prioridad.get(r['resumen']['estado'], 9),
        -r['alertas_pendientes'],
        r['instalacion'].nombre.lower(),
    ))
    fichas_plantas.sort(key=lambda f: (
        prioridad.get(f['resumen']['estado'], 9),
        f['planta'].dias_para_cosecha,
        f['planta'].codigo.lower(),
    ))

    alertas_recientes = list(
        alerta_base.select_related(
            'regla__sensor__instalacion',
            'regla__sensor__planta',
            'medicion',
        ).order_by('-fecha_generacion')[:25]
    )

    cumplimiento_promedio = (
        round(sum(porcentajes_rango) / len(porcentajes_rango), 1)
        if porcentajes_rango else None
    )
    disponibilidad_global = (
        round((total_conectadas / total_mediciones) * 100, 1)
        if total_mediciones else None
    )
    tasa_resolucion_alertas = (
        round((total_leidas / total_alertas) * 100, 1)
        if total_alertas else 100.0
    )

    invernaderos_unicos = {i.invernadero_id for i in instalaciones if i.invernadero_id}
    torres_activas = sum(1 for i in instalaciones if i.activa)

    return {
        'generado_en': timezone.localtime(timezone.now()),
        'periodo': periodo,
        'periodo_label': periodo_label,
        'periodos_opciones': [(k, v[0]) for k, v in PERIODOS_INFORME.items()],
        'filtro_inv': filtro_inv,
        'filtro_inst': filtro_inst,
        'invernaderos_disponibles': invernaderos_auth,
        'instalaciones_disponibles': instalaciones_auth,
        'filas_torres': filas_torres,
        'fichas_plantas': fichas_plantas,
        'alertas_recientes': alertas_recientes,
        'recomendaciones_exec': recomendaciones_exec[:10],
        'kpis': {
            'total_invernaderos': len(invernaderos_unicos),
            'total_torres': len(instalaciones),
            'torres_activas': torres_activas,
            'total_sensores': total_sensores_activos,
            'total_plantas': len(fichas_plantas),
            'plantas_riesgo': plantas_riesgo,
            'plantas_cosecha': plantas_cosecha,
            'total_mediciones': total_mediciones,
            'total_fallos': total_fallos,
            'disponibilidad_global': disponibilidad_global,
            'cumplimiento_promedio': cumplimiento_promedio,
            'total_alertas': total_alertas,
            'total_rojas': total_rojas,
            'total_azules': total_azules,
            'total_leidas': total_leidas,
            'total_pendientes': total_pendientes,
            'tasa_resolucion': tasa_resolucion_alertas,
        },
        'conteo_estados': conteo_estados,
        'usuario': request.user,
    }


@login_required(login_url='login')
def informe_gestion(request):
    """Vista ejecutiva del Informe de Gestión generado directamente desde el software."""
    contexto = _construir_datos_informe(request)
    return render(request, 'dashboard/informe_gestion.html', contexto)


@login_required(login_url='login')
def exportar_informe_csv(request):
    """Exporta el resumen del Informe de Gestión filtrado a CSV con BOM UTF-8."""
    datos = _construir_datos_informe(request)
    fecha_str = datos['generado_en'].strftime('%Y%m%d_%H%M')
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="AquaPlants_Informe_Gestion_{fecha_str}.csv"'
    response.write('\ufeff')

    writer = csv.writer(response, delimiter=';')
    writer.writerow(['INFORME DE GESTION OPERATIVA - AQUAPLANTS'])
    writer.writerow(['Generado el', datos['generado_en'].strftime('%d/%m/%Y %H:%M:%S')])
    writer.writerow(['Generado por', request.user.username])
    writer.writerow(['Periodo', datos['periodo_label']])
    writer.writerow([])
    writer.writerow([
        'Invernadero', 'Torre / Instalacion', 'Operativa', 'Estado Salud',
        '% En Rango', 'Sensores Activos', 'Plantas Activas',
        'Mediciones Periodo', 'Disponibilidad (%)', 'Fallos Enlace',
        'Alertas Periodo', 'Alertas Rojas', 'Alertas Azules', 'Alertas Sin Leer',
    ])
    for fila in datos['filas_torres']:
        inst = fila['instalacion']
        inv_nombre = inst.invernadero.nombre if inst.invernadero else 'Independiente'
        pct = fila['resumen']['porcentaje_en_rango']
        disp = fila['disponibilidad']
        writer.writerow([
            inv_nombre,
            inst.nombre,
            'Activa' if inst.activa else 'Inactiva',
            fila['resumen']['estado_label'],
            f'{pct}%' if pct is not None else 'Sin datos',
            fila['num_sensores'],
            fila['num_plantas'],
            fila['mediciones'],
            f'{disp}%' if disp is not None else 'Sin datos',
            fila['fallos_conexion'],
            fila['alertas_total'],
            fila['alertas_rojas'],
            fila['alertas_azules'],
            fila['alertas_pendientes'],
        ])
    return response
