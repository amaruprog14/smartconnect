"""Lectura de parámetros de consulta (?clave=valor) sin paquetes externos."""
import re

# Solo dígitos ASCII y un largo razonable: evita valores como '²' o números que la BD no admite.
ENTERO = re.compile(r'[0-9]{1,10}')


def entero_param(params, nombre, errores):
    """Devuelve el entero de ?nombre=, None si no viene, o anota el error en `errores`."""
    valor = params.get(nombre)
    if valor is None:
        return None
    if not ENTERO.fullmatch(valor):
        errores[nombre] = 'Debe ser un id numérico.'
        return None
    return int(valor)


def booleano_param(params, nombre, errores):
    """Devuelve True o False para ?nombre=true|false (sin distinguir mayúsculas), o None si no viene."""
    valor = params.get(nombre)
    if valor is None:
        return None
    if valor.lower() not in ('true', 'false'):
        errores[nombre] = 'Usa true o false.'
        return None
    return valor.lower() == 'true'


def opcion_param(params, nombre, opciones, errores):
    """Devuelve la opción de ?nombre= (sin distinguir mayúsculas) o anota el error con las válidas."""
    valor = params.get(nombre)
    if valor is None:
        return None
    por_texto = {opcion.upper(): opcion for opcion in opciones}
    if valor.upper() not in por_texto:
        errores[nombre] = f'Usa uno de: {", ".join(opciones)}.'
        return None
    return por_texto[valor.upper()]
