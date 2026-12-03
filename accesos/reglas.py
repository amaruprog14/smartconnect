"""Regla de decisión de un intento de acceso.

La usan la API (POST /api/intentos-acceso/) y las semillas (seed_demo), así
los datos de prueba siempre son coherentes con las reglas. No guarda nada:
solo lee la autorización y devuelve (resultado, motivo).
"""
from .models import AutorizacionAcceso, IntentoAcceso

Resultado = IntentoAcceso.Resultado
Motivo = IntentoAcceso.Motivo


def decidir_acceso(persona, punto_acceso, ahora):
    """Decide si `persona` puede abrir `punto_acceso` en el instante `ahora`.

    Las reglas se revisan en este orden y gana la primera que deniega:
      1. punto inactivo                      -> DENEGADO, ACCESO_INACTIVO
      2. sin autorización para ese punto     -> DENEGADO, SIN_AUTORIZACION
      3. autorización con activa=False       -> DENEGADO, AUTORIZACION_INACTIVA
      4. fuera de valida_desde/valida_hasta  -> DENEGADO, AUTORIZACION_FUERA_DE_VIGENCIA
      5. en otro caso                        -> PERMITIDO, AUTORIZADO
    """
    if not punto_acceso.activo:
        return Resultado.DENEGADO, Motivo.ACCESO_INACTIVO
    autorizacion = None
    if persona is not None:
        autorizacion = AutorizacionAcceso.objects.filter(persona=persona, punto_acceso=punto_acceso).first()
    if autorizacion is None:
        return Resultado.DENEGADO, Motivo.SIN_AUTORIZACION
    if not autorizacion.activa:
        return Resultado.DENEGADO, Motivo.AUTORIZACION_INACTIVA
    if not autorizacion.en_rango(ahora):
        return Resultado.DENEGADO, Motivo.AUTORIZACION_FUERA_DE_VIGENCIA
    return Resultado.PERMITIDO, Motivo.AUTORIZADO
