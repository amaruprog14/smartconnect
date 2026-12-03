from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet
from config.filtros import entero_param
from config.mixins import EliminacionProtegidaMixin
from config.permissions import (
    TerrenoPermission, TrabajadorTerrenoPermission, filtrar_terrenos, filtrar_trabajadores,
)
from .models import Terreno, TrabajadorTerreno
from .serializers import TerrenoSerializer, TrabajadorTerrenoSerializer

class TerrenoViewSet(EliminacionProtegidaMixin, ModelViewSet):
    queryset = Terreno.objects.select_related('administrador').order_by('id')
    serializer_class = TerrenoSerializer
    permission_classes = [IsAuthenticated, TerrenoPermission]
    mensaje_protegido = (
        'Este terreno tiene viviendas, puntos de acceso o trabajadores. Elimínalos antes de eliminar el terreno.'
    )

    def get_queryset(self):
        # Solo se filtra el listado. En detalle se busca entre todos para responder 403, no 404.
        queryset = super().get_queryset()
        return filtrar_terrenos(queryset, self.request.user) if self.action == 'list' else queryset

    def perform_update(self, serializer):
        # El administrador edita nombre, código y dirección, pero no puede ceder el terreno:
        # cambiar quién lo administra es una decisión del staff. Repetir el actual se permite.
        nuevo = serializer.validated_data.get('administrador')
        if (not self.request.user.is_staff and nuevo is not None
                and nuevo.pk != serializer.instance.administrador_id):
            raise PermissionDenied('Solo el personal (staff) puede cambiar el administrador de un terreno.')
        serializer.save()


class TrabajadorTerrenoViewSet(ReadOnlyModelViewSet):
    """Consulta de trabajadores (solo lectura): los propios y los de los terrenos que administra.

    Filtros: ?terreno=<id> y ?persona=<id>, aplicados después del alcance.
    """
    queryset = TrabajadorTerreno.objects.select_related('persona', 'terreno').order_by('id')
    serializer_class = TrabajadorTerrenoSerializer
    permission_classes = [IsAuthenticated, TrabajadorTerrenoPermission]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action != 'list':
            # En detalle se busca entre todos para responder 403, no 404.
            return queryset
        queryset = filtrar_trabajadores(queryset, self.request.user)
        errores = {}
        terreno = entero_param(self.request.query_params, 'terreno', errores)
        persona = entero_param(self.request.query_params, 'persona', errores)
        if errores:
            raise ValidationError(errores)
        if terreno is not None:
            queryset = queryset.filter(terreno_id=terreno)
        if persona is not None:
            queryset = queryset.filter(persona_id=persona)
        return queryset
