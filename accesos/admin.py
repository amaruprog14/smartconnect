from django.contrib import admin
from .models import AutorizacionAcceso, Credencial, IntentoAcceso, PuntoAcceso

@admin.register(PuntoAcceso)
class PuntoAccesoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'tipo', 'terreno', 'vivienda', 'activo']
    list_filter = ['tipo', 'activo', 'terreno']


@admin.register(AutorizacionAcceso)
class AutorizacionAccesoAdmin(admin.ModelAdmin):
    list_display = ['persona', 'punto_acceso', 'activa', 'valida_desde', 'valida_hasta']
    list_filter = ['activa', 'punto_acceso__terreno']
    search_fields = ['persona__nombres', 'persona__apellidos', 'punto_acceso__nombre']


@admin.register(Credencial)
class CredencialAdmin(admin.ModelAdmin):
    list_display = ['uid', 'persona', 'estado']
    list_filter = ['estado']
    search_fields = ['uid', 'persona__nombres', 'persona__apellidos']


@admin.register(IntentoAcceso)
class IntentoAccesoAdmin(admin.ModelAdmin):
    """Solo lectura: el historial no se agrega, edita ni elimina a mano."""
    list_display = ['fecha_hora', 'persona', 'punto_acceso', 'medio', 'resultado', 'motivo']
    list_filter = ['resultado', 'motivo', 'medio', 'punto_acceso__terreno']
    search_fields = ['persona__nombres', 'persona__apellidos', 'punto_acceso__nombre']
    date_hierarchy = 'fecha_hora'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
