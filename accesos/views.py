from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet, ModelViewSet
from config.mixins import EliminacionProtegidaMixin
from config.permissions import (
    IntentoAccesoPermission, PuntoAccesoPermission, exigir_administracion_terreno, filtrar_puntos_acceso,
)
from .models import IntentoAcceso, PuntoAcceso
from .reglas import decidir_acceso
from .serializers import IntentoAccesoSerializer, PuntoAccesoSerializer, SolicitudIntentoSerializer

# Campos que decide el servidor: si el cliente los envía, se rechaza el intento.
CAMPOS_DEL_SERVIDOR = ('persona', 'resultado', 'motivo', 'fecha_hora', 'medio')

class PuntoAccesoViewSet(EliminacionProtegidaMixin, ModelViewSet):
    queryset = PuntoAcceso.objects.select_related('terreno').order_by('id')
    serializer_class = PuntoAccesoSerializer
    permission_classes = [IsAuthenticated, PuntoAccesoPermission]
    # PROTECT desde IntentoAcceso: el historial no se pierde al borrar el punto.
    mensaje_protegido = (
        'Este punto de acceso tiene intentos registrados en el historial, que no se borran. '
        'Desactívalo (activo=false) en vez de eliminarlo.'
    )

    def get_queryset(self):
        # Solo se filtra el listado. En detalle se busca entre todos para responder 403, no 404.
        queryset = super().get_queryset()
        return filtrar_puntos_acceso(queryset, self.request.user) if self.action == 'list' else queryset

    def perform_create(self, serializer):
        exigir_administracion_terreno(self.request.user, serializer.validated_data['terreno'])
        serializer.save()

    def perform_update(self, serializer):
        terreno = serializer.validated_data.get('terreno', serializer.instance.terreno)
        exigir_administracion_terreno(self.request.user, terreno)
        serializer.save()


class IntentoAccesoViewSet(GenericViewSet):
    """Operación de control de accesos: POST /api/intentos-acceso/ con {"acceso": <id del punto>}.

    El cliente solo indica el punto. El servidor toma la persona de la cuenta,
    la fecha y hora actuales y calcula el resultado con decidir_acceso(). Un
    DENEGADO también responde 201: el intento quedó registrado en el historial.
    """
    queryset = IntentoAcceso.objects.select_related('persona', 'punto_acceso')
    serializer_class = IntentoAccesoSerializer
    permission_classes = [IsAuthenticated, IntentoAccesoPermission]

    def create(self, request, *args, **kwargs):
        # Orden: 401 (autenticación) y 403 (sin persona) ya se aplicaron; luego 400, 404 y el guardado.
        datos = request.data
        if not isinstance(datos, dict):
            raise ValidationError({'detail': 'El body debe ser un objeto JSON, por ejemplo {"acceso": 1}.'})
        enviados = [campo for campo in CAMPOS_DEL_SERVIDOR if campo in datos]
        if enviados:
            raise ValidationError({'detail': (
                f'Estos campos los calcula el servidor: {", ".join(enviados)}. Envía solo "acceso".'
            )})
        solicitud = SolicitudIntentoSerializer(data=datos)
        solicitud.is_valid(raise_exception=True)
        punto = PuntoAcceso.objects.filter(pk=solicitud.validated_data['acceso']).first()
        if punto is None:
            raise NotFound('El punto de acceso no existe.')

        persona = request.user.persona
        ahora = timezone.now()
        resultado, motivo = decidir_acceso(persona, punto, ahora)
        intento = IntentoAcceso.objects.create(
            persona=persona, punto_acceso=punto, medio=IntentoAcceso.Medio.APP, fecha_hora=ahora,
            resultado=resultado, motivo=motivo,
        )
        return Response(self.get_serializer(intento).data, status=status.HTTP_201_CREATED)
