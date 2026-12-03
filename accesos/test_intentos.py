"""Operación de control de accesos: POST /api/intentos-acceso/."""
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase
from accesos.models import Credencial, IntentoAcceso
from config.pruebas import agregar_control_accesos, cliente, crear_escenario

URL = '/api/intentos-acceso/'


class RegistrarIntentoTests(APITestCase):
    def setUp(self):
        self.e = agregar_control_accesos(crear_escenario())

    def intentar(self, usuario, punto):
        return cliente(usuario).post(URL, {'acceso': punto.pk}, format='json')

    def assertIntento(self, response, persona, punto, resultado, motivo):
        """201, respuesta completa y una fila guardada con lo que calculó el servidor."""
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(IntentoAcceso.objects.count(), 1)
        intento = IntentoAcceso.objects.get()
        self.assertEqual(
            (intento.persona, intento.punto_acceso, intento.medio, intento.resultado, intento.motivo),
            (persona, punto, 'APP', resultado, motivo),
        )
        self.assertLess(abs(timezone.now() - intento.fecha_hora), timedelta(seconds=10))
        datos = response.data
        self.assertEqual(
            {k: datos[k] for k in ('id', 'acceso', 'acceso_nombre', 'terreno', 'persona', 'persona_nombre',
                                    'resultado', 'motivo')},
            {'id': intento.pk, 'acceso': punto.pk, 'acceso_nombre': punto.nombre, 'terreno': punto.terreno_id,
             'persona': persona.pk, 'persona_nombre': str(persona), 'resultado': resultado, 'motivo': motivo},
        )
        self.assertIn('fecha_hora', datos)
        # Por APP: medio APP y sin credencial ni campos RFID.
        self.assertEqual((datos['medio'], datos['credencial']), ('APP', None))
        self.assertEqual((intento.credencial, intento.uid_recibido, intento.estado_dispositivo,
                          intento.contexto_proximidad), (None, None, None, None))

    def assertSinCambios(self, response, codigo):
        self.assertEqual(response.status_code, codigo, getattr(response, 'data', None))
        self.assertFalse(IntentoAcceso.objects.exists())

    def test_residente_autorizado_permitido(self):
        self.assertIntento(self.intentar(self.e.u_diego, self.e.p1), self.e.diego, self.e.p1,
                           'PERMITIDO', 'AUTORIZADO')

    def test_residente_en_acceso_sin_autorizacion_denegado(self):
        self.assertIntento(self.intentar(self.e.u_diego, self.e.p4), self.e.diego, self.e.p4,
                           'DENEGADO', 'SIN_AUTORIZACION')

    def test_trabajador_sin_vivienda_autorizado_permitido(self):
        self.assertFalse(self.e.tomas.participaciones.exists())
        self.assertIntento(self.intentar(self.e.u_tomas, self.e.p1), self.e.tomas, self.e.p1,
                           'PERMITIDO', 'AUTORIZADO')

    def test_autorizacion_inactiva(self):
        self.e.aut_diego_p1.activa = False
        self.e.aut_diego_p1.save()
        self.assertIntento(self.intentar(self.e.u_diego, self.e.p1), self.e.diego, self.e.p1,
                           'DENEGADO', 'AUTORIZACION_INACTIVA')

    def test_autorizacion_fuera_de_vigencia(self):
        self.e.aut_diego_p1.valida_desde = timezone.now() + timedelta(days=1)
        self.e.aut_diego_p1.save()
        self.assertIntento(self.intentar(self.e.u_diego, self.e.p1), self.e.diego, self.e.p1,
                           'DENEGADO', 'AUTORIZACION_FUERA_DE_VIGENCIA')

    def test_punto_inactivo(self):
        self.assertIntento(self.intentar(self.e.u_diego, self.e.p5), self.e.diego, self.e.p5,
                           'DENEGADO', 'ACCESO_INACTIVO')

    def test_punto_inexistente_responde_404(self):
        response = cliente(self.e.u_diego).post(URL, {'acceso': 999999}, format='json')
        self.assertSinCambios(response, 404)
        self.assertIn('no existe', response.data['detail'])

    def test_sin_acceso_o_no_entero_responde_400(self):
        diego = cliente(self.e.u_diego)
        for body in ({}, {'acceso': 'abc'}, {'acceso': None}, {'acceso': 1.5}, {'acceso': 2 ** 40}):
            response = diego.post(URL, body, format='json')
            self.assertSinCambios(response, 400)
            self.assertIn('acceso', response.data, body)
        self.assertSinCambios(diego.post(URL, [1], format='json'), 400)

    def test_campos_calculados_por_el_servidor_responden_400(self):
        diego = cliente(self.e.u_diego)
        credencial = Credencial.objects.create(uid='RFID-TEST', persona=self.e.diego)
        for extra in ({'persona': self.e.ana.pk}, {'resultado': 'PERMITIDO'}, {'motivo': 'AUTORIZADO'},
                      {'fecha_hora': '2026-01-01T00:00:00Z'}, {'medio': 'APP'}, {'medio': 'RFID'},
                      {'credencial': credencial.pk}, {'uid_recibido': 'RFID-TEST'},
                      {'estado_dispositivo': 'ABIERTO'}, {'contexto_proximidad': 'cerca'}):
            response = diego.post(URL, {'acceso': self.e.p4.pk, **extra}, format='json')
            self.assertSinCambios(response, 400)
            self.assertIn('Estos campos los calcula el servidor', response.data['detail'])
            self.assertIn(next(iter(extra)), response.data['detail'])

    def test_sin_token_o_token_invalido_responde_401(self):
        self.assertSinCambios(APIClient().post(URL, {'acceso': self.e.p1.pk}, format='json'), 401)
        anonimo = APIClient(HTTP_AUTHORIZATION='Bearer token-falso')
        self.assertSinCambios(anonimo.post(URL, {'acceso': self.e.p1.pk}, format='json'), 401)

    def test_cuenta_sin_persona_responde_403(self):
        for usuario in (self.e.u_sin_persona, self.e.u_staff):
            response = self.intentar(usuario, self.e.p1)
            self.assertSinCambios(response, 403)
            self.assertIn('persona', response.data['detail'])
