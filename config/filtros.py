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
