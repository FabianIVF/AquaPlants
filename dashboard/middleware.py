import logging
import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import redirect

logger = logging.getLogger('dashboard')


class InactividadSesionMiddleware:
    """
    Cierra automáticamente la sesión tras superar SESSION_INACTIVITY_SECONDS
    (15 minutos por defecto). El polling en segundo plano (/live/) no renueva
    la marca de actividad humana, evitando sesiones abiertas indefinidamente.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            limite = getattr(settings, 'SESSION_INACTIVITY_SECONDS', 900)
            ahora = time.time()
            ultima = request.session.get('_ultima_actividad_ts')
            es_polling_live = request.path.endswith('/live/')

            if ultima is not None and (ahora - float(ultima)) > limite:
                usuario = request.user.username
                logout(request)
                logger.info('Sesión expirada por inactividad (%ss) para usuario "%s".', limite, usuario)
                if es_polling_live or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'error': 'Sesión expirada por inactividad.'}, status=401)
                messages.warning(
                    request,
                    'Tu sesión se cerró automáticamente tras 15 minutos de inactividad.',
                )
                return redirect('login')

            if not es_polling_live:
                request.session['_ultima_actividad_ts'] = ahora

        return self.get_response(request)
