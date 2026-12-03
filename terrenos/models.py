from django.db import models

class Terreno(models.Model):
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=200)
    administrador = models.ForeignKey(
        'personas.Persona',
        on_delete=models.PROTECT,
        related_name='terrenos_administrados',
    )

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.nombre


class TrabajadorTerreno(models.Model):
    """Persona que trabaja en un terreno (conserje, jardinero, guardia) sin vivir en una vivienda."""

    # CASCADE: el vínculo laboral no tiene sentido sin la persona.
    persona = models.ForeignKey('personas.Persona', on_delete=models.CASCADE, related_name='trabajos')
    # PROTECT: no se elimina un terreno mientras tenga trabajadores registrados.
    terreno = models.ForeignKey(Terreno, on_delete=models.PROTECT, related_name='trabajadores')
    funcion = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['id']
        verbose_name = 'trabajador del terreno'
        verbose_name_plural = 'trabajadores del terreno'
        constraints = [
            models.UniqueConstraint(fields=['persona', 'terreno'], name='trabajador_unico_por_terreno'),
        ]

    def __str__(self):
        return f'{self.persona} - {self.funcion} en {self.terreno}'
