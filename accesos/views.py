from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.mixins import ListModelMixin, RetrieveModelMixin
from rest_framework.viewsets import GenericViewSet, ModelViewSet, ReadOnlyModelViewSet
from config.filtros import booleano_param, entero_param, opcion_param, texto_param
from config.mixins import EliminacionProtegidaMixin
from config.permissions import (
    AutorizacionAccesoPermission, CredencialPermission, IntentoAccesoPermission, PuntoAccesoPermission,
    exigir_administracion_terreno, filtrar_autorizaciones, filtrar_credenciales, filtrar_intentos,
    filtrar_puntos_acceso,
)
from config.paginacion import PaginacionOpcional
from .historial import HistorialPagination, filtrar_historial
from .models import AutorizacionAcceso, Credencial, IntentoAcceso, PuntoAcceso
from .reglas import decidir_acceso
from .serializers import (
    AutorizacionAccesoSerializer, CredencialSerializer, IntentoAccesoSerializer, PuntoAccesoSerializer,
    SolicitudIntentoSerializer,
)

# Campos que decide el servidor: si el cliente los envía, se rechaza el intento. Los del flujo
# RFID (credencial, uid_recibido, estado_dispositivo, contexto_proximidad) llegarán desde el
# lector en la siguiente entrega, no desde la app.
CAMPOS_DEL_SERVIDOR = (
    'persona', 'resultado', 'motivo', 'fecha_hora', 'medio',
    'credencial', 'uid_recibido', 'estado_dispositivo', 'contexto_proximidad',
)

class PuntoAccesoViewSet(EliminacionProtegidaMixin, ModelViewSet):
    queryset = PuntoAcceso.objects.select_related('terreno').order_by('id')
    serializer_class = PuntoAccesoSerializer
    permission_classes = [IsAuthenticated, PuntoAccesoPermission]
    pagination_class = PaginacionOpcional  # Solo pagina si viene ?page= (formato de la entrega 2).
    # PROTECT desde IntentoAcceso: el historial no se pierde al borrar el punto.
    mensaje_protegido = (
        'Este punto de acceso tiene intentos registrados en el historial, que no se borran. '
        'Desactívalo (activo=false) en vez de eliminarlo.'
    )

    def get_queryset(self):
        # Solo se filtra el listado. En detalle se busca entre todos para responder 403, no 404.
        queryset = super().get_queryset()
        if self.action != 'list':
            return queryset
        # Primero el alcance y después los filtros: un filtro nunca amplía lo visible.
        queryset = filtrar_puntos_acceso(queryset, self.request.user)
        params, errores = self.request.query_params, {}
        terreno = entero_param(params, 'terreno', errores)
        vivienda = entero_param(params, 'vivienda', errores)
        comun = booleano_param(params, 'comun', errores)
        tipo = opcion_param(params, 'tipo', PuntoAcceso.Tipo.values, errores)
        activo = booleano_param(params, 'activo', errores)
        nombre = texto_param(params, 'nombre', errores)
        if errores:
            raise ValidationError(errores)
        if terreno is not None:
            queryset = queryset.filter(terreno_id=terreno)
        if vivienda is not None:
            queryset = queryset.filter(vivienda_id=vivienda)
        if comun is not None:
            # Un punto común no tiene vivienda.
            queryset = queryset.filter(vivienda__isnull=comun)
        if tipo is not None:
            queryset = queryset.filter(tipo=tipo)
        if activo is not None:
            queryset = queryset.filter(activo=activo)
        if nombre is not None:
            queryset = queryset.filter(nombre__icontains=nombre)
        return queryset

    def perform_create(self, serializer):
        exigir_administracion_terreno(self.request.user, serializer.validated_data['terreno'])
        serializer.save()

    def perform_update(self, serializer):
        terreno = serializer.validated_data.get('terreno', serializer.instance.terreno)
        exigir_administracion_terreno(self.request.user, terreno)
        serializer.save()


class IntentoAccesoViewSet(ListModelMixin, RetrieveModelMixin, GenericViewSet):
    """Intentos de acceso: registrar uno (POST) y consultar el historial (GET).

    POST /api/intentos-acceso/ con {"acceso": <id del punto>}: el cliente solo
    indica el punto. El servidor toma la persona de la cuenta, la fecha y hora
    actuales y calcula el resultado con decidir_acceso(). Un DENEGADO también
    responde 201: el intento quedó registrado en el historial.

    GET lista (paginado y con filtros) o muestra un intento. No hay PUT, PATCH
    ni DELETE: el historial solo crece (405).

    Por ahora solo existe el medio APP. El flujo RFID (un lector envía el uid de
    una Credencial y el estado del dispositivo) queda para la siguiente entrega;
    los campos ya existen en IntentoAcceso y quedan en null.
    """
    queryset = IntentoAcceso.objects.select_related('persona', 'punto_acceso__terreno').order_by('-fecha_hora', '-id')
    serializer_class = IntentoAccesoSerializer
    permission_classes = [IsAuthenticated, IntentoAccesoPermission]
    pagination_class = HistorialPagination

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action != 'list':
            # En detalle se busca entre todos para responder 403, no 404, como en el resto del proyecto.
            return queryset
        # Primero el alcance y después los filtros: un filtro nunca amplía lo visible.
        queryset = filtrar_intentos(queryset, self.request.user)
        return filtrar_historial(queryset, self.request.query_params)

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


class AutorizacionAccesoViewSet(ReadOnlyModelViewSet):
    """Consulta de autorizaciones (solo lectura): las propias y las de los puntos de los terrenos que administra.

    Filtros: ?persona=<id>, ?acceso=<id>, ?terreno=<id> y ?activa=true|false, después del alcance.
    vigente se calcula con accesos.reglas.autorizacion_vigente en el momento de la consulta.
    """
    queryset = AutorizacionAcceso.objects.select_related('persona', 'punto_acceso').order_by('id')
    serializer_class = AutorizacionAccesoSerializer
    permission_classes = [IsAuthenticated, AutorizacionAccesoPermission]
    pagination_class = PaginacionOpcional  # Solo pagina si viene ?page= (formato de la entrega 2).

    def get_serializer_context(self):
        # Una sola hora para toda la respuesta: todas las filas se evalúan en el mismo instante.
        return {**super().get_serializer_context(), 'ahora': timezone.now()}

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action != 'list':
            return queryset
        queryset = filtrar_autorizaciones(queryset, self.request.user)
        params, errores = self.request.query_params, {}
        persona = entero_param(params, 'persona', errores)
        acceso = entero_param(params, 'acceso', errores)
        terreno = entero_param(params, 'terreno', errores)
        activa = booleano_param(params, 'activa', errores)
        if errores:
            raise ValidationError(errores)
        if persona is not None:
            queryset = queryset.filter(persona_id=persona)
        if acceso is not None:
            queryset = queryset.filter(punto_acceso_id=acceso)
        if terreno is not None:
            queryset = queryset.filter(punto_acceso__terreno_id=terreno)
        if activa is not None:
            queryset = queryset.filter(activa=activa)
        return queryset


class CredencialViewSet(ReadOnlyModelViewSet):
    """Consulta de credenciales (solo lectura): solo las propias; el staff ve todas.

    Administrar un terreno no da acceso a las credenciales de otras personas. Filtro: ?estado=.
    """
    queryset = Credencial.objects.select_related('persona').order_by('id')
    serializer_class = CredencialSerializer
    permission_classes = [IsAuthenticated, CredencialPermission]
    pagination_class = PaginacionOpcional  # Solo pagina si viene ?page= (formato de la entrega 2).

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action != 'list':
            return queryset
        queryset = filtrar_credenciales(queryset, self.request.user)
        errores = {}
        estado = opcion_param(self.request.query_params, 'estado', Credencial.Estado.values, errores)
        if errores:
            raise ValidationError(errores)
        if estado is not None:
            queryset = queryset.filter(estado=estado)
        return queryset
