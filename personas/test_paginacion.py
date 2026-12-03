"""Paginación opcional (?page=) en todos los listados, sobre los datos de seed_demo."""
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APITestCase
from config.pruebas import cliente
from viviendas.models import Vivienda

HASHER_RAPIDO = ['django.contrib.auth.hashers.MD5PasswordHasher']


@override_settings(PASSWORD_HASHERS=HASHER_RAPIDO)
class PaginacionOpcionalTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', verbosity=0)
        cls.u = {u.username: u for u in get_user_model().objects.all()}
        casa1 = Vivienda.objects.get(terreno__codigo='TER-001', identificador='Casa 1')
        cls.listados = [
            '/api/personas/', '/api/terrenos/', '/api/viviendas/', f'/api/viviendas/{casa1.pk}/participaciones/',
            '/api/puntos-acceso/', '/api/trabajadores-terreno/', '/api/autorizaciones-acceso/', '/api/credenciales/',
        ]

    def get(self, url, usuario='staff', codigo=200):
        response = cliente(self.u[usuario]).get(url)
        self.assertEqual(response.status_code, codigo, (url, getattr(response, 'data', None)))
        return response.data

    def test_sin_page_cada_listado_sigue_siendo_una_lista(self):
        for url in self.listados:
            self.assertIsInstance(self.get(url), list, url)
        # El historial no cambia: siempre paginado.
        self.assertEqual(set(self.get('/api/intentos-acceso/')), {'count', 'next', 'previous', 'results'})

    def test_con_page_cada_listado_responde_paginado(self):
        for url in self.listados:
            completo = self.get(url)
            pagina = self.get(url + '?page=1')
            self.assertEqual(set(pagina), {'count', 'next', 'previous', 'results'}, url)
            self.assertEqual(pagina['count'], len(completo), url)
            self.assertEqual(pagina['results'], completo[:10], url)  # Mismo orden y mismos campos.
            self.assertIsNone(pagina['previous'], url)

    def test_paginas_de_10_sin_repetir_ni_saltar(self):
        p1, p2 = self.get('/api/personas/?page=1'), self.get('/api/personas/?page=2')
        self.assertEqual((p1['count'], len(p1['results']), len(p2['results'])), (100, 10, 10))
        self.assertIn('page=2', p1['next'])
        self.assertIsNotNone(p2['previous'])
        self.assertFalse({p['id'] for p in p1['results']} & {p['id'] for p in p2['results']})
        # Recorriendo todas las páginas se obtiene exactamente la lista completa, en el mismo orden.
        vistos, url = [], '/api/puntos-acceso/?page=1'
        while url:
            pagina = self.get(url)
            vistos += [p['id'] for p in pagina['results']]
            url = pagina['next'].replace('http://testserver', '') if pagina['next'] else None
        self.assertEqual(vistos, [p['id'] for p in self.get('/api/puntos-acceso/')])
        self.assertEqual(len(vistos), 105)

    def test_pagina_inexistente_o_invalida_responde_404(self):
        for query in ('?page=999', '?page=0', '?page=abc'):
            response = cliente(self.u['staff']).get('/api/personas/' + query)
            self.assertEqual(response.status_code, 404, query)
            self.assertEqual(response.data['detail'], 'Página inválida.', query)
        # Comportamiento estándar de DRF: ?page= vacío es la página 1.
        self.assertEqual(self.get('/api/personas/?page=')['results'], self.get('/api/personas/?page=1')['results'])
        # Casa 1 tiene 3 participaciones: solo existe la página 1.
        self.assertEqual(self.get(self.listados[3] + '?page=1', usuario='diego')['count'], 3)
        self.get(self.listados[3] + '?page=2', usuario='diego', codigo=404)

    def test_page_con_filtro_cuenta_solo_los_filtrados(self):
        filtrados = self.get('/api/personas/?nombre=rojas')
        pagina = self.get('/api/personas/?nombre=rojas&page=1')
        self.assertEqual(pagina['count'], len(filtrados))
        self.assertTrue(all('rojas' in f'{p["nombres"]} {p["apellidos"]}'.lower() for p in pagina['results']))
        self.assertGreater(pagina['count'], 1)
        self.get('/api/personas/?nombre=&page=1', codigo=400)  # El filtro inválido sigue respondiendo 400.

    def test_page_respeta_el_alcance(self):
        pagina = self.get('/api/personas/?page=1', usuario='diego')
        self.assertEqual((pagina['count'], [p['codigo'] for p in pagina['results']]), (1, ['PER-002']))
        self.assertEqual(self.get('/api/puntos-acceso/?page=1', usuario='sofia')['count'], 0)
        self.assertEqual(self.get('/api/credenciales/?page=1', usuario='ana')['count'], 1)
