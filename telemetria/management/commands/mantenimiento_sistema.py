from datetime import timedelta
import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone

from telemetria.models import (
    AlertaGenerada,
    Instalacion,
    Invernadero,
    Medicion,
    Planta,
    ReglaAlerta,
    Sensor,
)


class Command(BaseCommand):
    help = (
        'Ejecuta diagnóstico operativo, respaldo JSON o depuración controlada '
        'de mediciones antiguas como soporte al Plan de Mantención de AquaPlants.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--diagnostico',
            action='store_true',
            help='Muestra estado de integridad de BD, roles RBAC, sensores y alertas.',
        )
        parser.add_argument(
            '--dias',
            type=int,
            default=90,
            help='Umbral de antigüedad en días para auditar o depurar mediciones (por defecto: 90).',
        )
        parser.add_argument(
            '--purgar-mediciones',
            action='store_true',
            help='Identifica (y elimina si se pasa --confirmar) mediciones conectadas antiguas sin alerta asociada.',
        )
        parser.add_argument(
            '--confirmar',
            action='store_true',
            help='Confirma la eliminación física al usar --purgar-mediciones.',
        )
        parser.add_argument(
            '--respaldar-json',
            type=str,
            default='',
            help='Ruta de archivo JSON para exportar respaldo completo de datos (dumpdata).',
        )

    def handle(self, *args, **options):
        ejecutado = False
        dias = max(1, options['dias'])

        if options['respaldar_json']:
            ejecutado = True
            self._respaldar_json(options['respaldar_json'])

        if options['purgar_mediciones']:
            ejecutado = True
            self._purgar_mediciones(dias=dias, confirmar=options['confirmar'])

        if options['diagnostico'] or not ejecutado:
            self._diagnostico(dias=dias)

    def _diagnostico(self, dias):
        corte = timezone.now() - timedelta(days=dias)
        total_inv = Invernadero.objects.count()
        total_inst = Instalacion.objects.count()
        inst_activas = Instalacion.objects.filter(activa=True).count()
        total_plantas = Planta.objects.count()
        sensores_activos = Sensor.objects.filter(activo=True).count()
        sensores_sin_regla = Sensor.objects.filter(activo=True, reglas__isnull=True).count()
        total_mediciones = Medicion.objects.count()
        mediciones_antiguas = Medicion.objects.filter(timestamp__lt=corte).count()
        alertas_pendientes = AlertaGenerada.objects.filter(leida=False).count()
        total_usuarios = User.objects.filter(is_active=True).count()

        roles_esperados = {'Administrador', 'Encargado de cultivo', 'Supervisor', 'Dispositivo IoT'}
        roles_presentes = set(Group.objects.values_list('name', flat=True))
        roles_faltantes = sorted(roles_esperados - roles_presentes)

        integridad_bd = 'OK'
        if settings.DATABASES['default']['ENGINE'].endswith('sqlite3'):
            with connection.cursor() as cursor:
                cursor.execute('PRAGMA integrity_check;')
                row = cursor.fetchone()
                integridad_bd = row[0] if row else 'desconocido'

        resumen = {
            'motor_bd': settings.DB_ENGINE,
            'integridad_bd': integridad_bd,
            'invernaderos': total_inv,
            'instalaciones_activas': f'{inst_activas}/{total_inst}',
            'plantas': total_plantas,
            'sensores_activos': sensores_activos,
            'sensores_sin_regla': sensores_sin_regla,
            'mediciones_totales': total_mediciones,
            f'mediciones_mayores_{dias}d': mediciones_antiguas,
            'alertas_sin_leer': alertas_pendientes,
            'usuarios_activos': total_usuarios,
            'roles_faltantes': roles_faltantes,
        }

        self.stdout.write(self.style.SUCCESS('=== Diagnóstico de Mantención AquaPlants ==='))
        for clave, valor in resumen.items():
            self.stdout.write(f' - {clave}: {valor}')

        if roles_faltantes:
            self.stdout.write(self.style.WARNING(
                f'Faltan grupos RBAC ({", ".join(roles_faltantes)}). Ejecuta: python manage.py setup_roles'
            ))
        return json.dumps(resumen, ensure_ascii=False)

    def _purgar_mediciones(self, dias, confirmar):
        corte = timezone.now() - timedelta(days=dias)
        # Conserva mediciones con alerta asociada o fallo de enlace para auditoría técnica
        candidatas = Medicion.objects.filter(
            timestamp__lt=corte,
            estado_conexion=True,
            alertagenerada__isnull=True,
        )
        cantidad = candidatas.count()
        if not confirmar:
            self.stdout.write(
                f'Simulación (dry-run): {cantidad} medición(es) elegibles para purga (> {dias} días).'
            )
            return

        eliminadas, _ = candidatas.delete()
        self.stdout.write(self.style.SUCCESS(
            f'Depuración completada: {eliminadas} registro(s) antiguo(s) eliminados (> {dias} días).'
        ))

    def _respaldar_json(self, destino):
        ruta = Path(destino)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open('w', encoding='utf-8') as f:
            call_command(
                'dumpdata',
                'telemetria',
                'auth.user',
                'auth.group',
                indent=2,
                stdout=f,
            )
        self.stdout.write(self.style.SUCCESS(f'Respaldo JSON generado correctamente en: {ruta}'))
