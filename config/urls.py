from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from personas.views import PersonaViewSet
from terrenos.views import TerrenoViewSet, TrabajadorTerrenoViewSet
from viviendas.views import ViviendaViewSet
from accesos.views import AutorizacionAccesoViewSet, CredencialViewSet, IntentoAccesoViewSet, PuntoAccesoViewSet

router = DefaultRouter()
router.register('personas', PersonaViewSet, basename='persona')
router.register('terrenos', TerrenoViewSet, basename='terreno')
router.register('viviendas', ViviendaViewSet, basename='vivienda')
router.register('puntos-acceso', PuntoAccesoViewSet, basename='punto-acceso')
router.register('intentos-acceso', IntentoAccesoViewSet, basename='intento-acceso')
# Consultas de solo lectura (sin POST, PUT, PATCH ni DELETE).
router.register('trabajadores-terreno', TrabajadorTerrenoViewSet, basename='trabajador-terreno')
router.register('autorizaciones-acceso', AutorizacionAccesoViewSet, basename='autorizacion-acceso')
router.register('credenciales', CredencialViewSet, basename='credencial')
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/', include(router.urls)),
]
