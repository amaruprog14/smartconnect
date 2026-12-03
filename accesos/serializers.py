from rest_framework import serializers
from .models import IntentoAcceso, PuntoAcceso

class PuntoAccesoSerializer(serializers.ModelSerializer):
    terreno_nombre = serializers.CharField(source='terreno.nombre', read_only=True)

    class Meta:
        model = PuntoAcceso
        fields = ['id', 'terreno', 'terreno_nombre', 'vivienda', 'nombre', 'tipo', 'activo']
        read_only_fields = ['id', 'terreno_nombre']

    def validate(self, attrs):
        # En PATCH puede venir solo uno de los dos campos: se completa con el valor guardado.
        terreno = attrs.get('terreno', getattr(self.instance, 'terreno', None))
        vivienda = attrs.get('vivienda', getattr(self.instance, 'vivienda', None))
        if vivienda is not None and terreno is not None and vivienda.terreno_id != terreno.pk:
            raise serializers.ValidationError(
                {'vivienda': 'La vivienda debe pertenecer al mismo terreno del punto de acceso.'}
            )
        return attrs


class IntentoAccesoSerializer(serializers.ModelSerializer):
    """Respuesta de un intento registrado. Todo lo calcula el servidor."""
    acceso = serializers.IntegerField(source='punto_acceso_id', read_only=True)
    acceso_nombre = serializers.CharField(source='punto_acceso.nombre', read_only=True)
    terreno = serializers.IntegerField(source='punto_acceso.terreno_id', read_only=True)
    persona_nombre = serializers.SerializerMethodField()

    class Meta:
        model = IntentoAcceso
        fields = ['id', 'acceso', 'acceso_nombre', 'terreno', 'persona', 'persona_nombre', 'medio', 'credencial',
                  'fecha_hora', 'resultado', 'motivo']
        read_only_fields = fields

    def get_persona_nombre(self, intento):
        # persona puede ser null (credencial desconocida, en entregas futuras).
        return str(intento.persona) if intento.persona_id else None


class SolicitudIntentoSerializer(serializers.Serializer):
    """Body de POST /api/intentos-acceso/: solo el id del punto de acceso."""
    # Tope del id entero de la BD: un número mayor no es un id válido (400).
    acceso = serializers.IntegerField(max_value=2147483647)
