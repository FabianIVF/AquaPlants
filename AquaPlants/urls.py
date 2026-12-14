from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.contrib.auth import logout
from django.shortcuts import redirect


def cerrar_sesion(request):
    """
    Cierra la sesión solo mediante POST (mitiga CSRF de cierre forzado de sesión)
    y redirige al login. Las peticiones GET redirigen sin cerrar sesión.
    """
    if request.method == 'POST':
        logout(request)
        return redirect('login')
    return redirect('inicio_dashboard')


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('telemetria.urls')),
    path('dashboard/', include('dashboard.urls')),
    # Redirige la raíz "/" al dashboard automáticamente
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
    # Logout propio del dashboard compatible con enlaces GET y formularios POST
    path('logout/', cerrar_sesion, name='logout'),
]
