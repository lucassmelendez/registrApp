import re
import time
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.hashers import check_password
from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.urls import Resolver404, resolve
from django.utils import timezone
from rest_framework.test import APIClient

from .auth_views import make_token
from .models import Asistencia, PasswordResetCode, alumno, materias, profesor

REGISTRO = '/api/auth/registro/'
LOGIN = '/api/auth/login/'
EXISTE = '/api/auth/correo-existe/'
SOLICITAR = '/api/auth/restablecer/solicitar/'
CONFIRMAR = '/api/auth/restablecer/confirmar/'


def datos_registro(**over):
    d = {'nombre': 'Ana', 'apellido': 'Lagos', 'edad': 20, 'correo': 'ana@duocuc.cl',
         'password': 'secreto1', 'password2': 'secreto1'}
    d.update(over)
    return d


class RegistroTests(TestCase):
    def setUp(self):
        self.c = APIClient()

    def test_registro_ok_hashes_password_and_normalizes_correo(self):
        r = self.c.post(REGISTRO, datos_registro(correo='  Ana@DuocUC.cl '), format='json')
        self.assertEqual(r.status_code, 201)
        self.assertIn('mensaje', r.data)
        self.assertEqual(r.data['usuario']['correo'], 'ana@duocuc.cl')
        self.assertNotIn('password', r.data['usuario'])
        self.assertNotIn('password2', r.data['usuario'])
        a = alumno.objects.get(id=r.data['usuario']['id'])
        self.assertNotEqual(a.password, 'secreto1')
        self.assertTrue(check_password('secreto1', a.password))
        self.assertEqual(a.password2, '')

    def test_registro_correo_duplicado(self):
        self.c.post(REGISTRO, datos_registro(), format='json')
        r = self.c.post(REGISTRO, datos_registro(correo='ANA@duocuc.cl'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('error', r.data)
        self.assertEqual(alumno.objects.count(), 1)

    def test_registro_password_no_coincide(self):
        r = self.c.post(REGISTRO, datos_registro(password2='otra123'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('error', r.data)
        self.assertEqual(alumno.objects.count(), 0)

    def test_registro_password_corta(self):
        r = self.c.post(REGISTRO, datos_registro(password='123', password2='123'), format='json')
        self.assertEqual(r.status_code, 400)


class LoginTests(TestCase):
    def setUp(self):
        self.c = APIClient()
        self.c.post(REGISTRO, datos_registro(), format='json')

    def test_login_alumno(self):
        r = self.c.post(LOGIN, {'correo': ' ANA@duocuc.cl', 'password': 'secreto1'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['tipo'], 'alumno')
        self.assertEqual(r.data['usuario']['correo'], 'ana@duocuc.cl')
        self.assertNotIn('password', r.data['usuario'])

    def test_login_profesor(self):
        from .auth_views import hash_password
        profesor.objects.create(nombre='Pía', apellido='Vera', edad=40, curso='X',
                                correo='pia@profesor.duoc.cl', password=hash_password('clave123'))
        r = self.c.post(LOGIN, {'correo': 'pia@profesor.duoc.cl', 'password': 'clave123'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['tipo'], 'profesor')
        self.assertNotIn('password', r.data['usuario'])

    def test_login_legacy_plaintext_is_upgraded(self):
        profesor.objects.create(nombre='Leo', apellido='Gil', edad=33, curso='Y',
                                correo='leo@profesor.duoc.cl', password='viejo123', password2='viejo123')
        alumno.objects.create(nombre='Old', apellido='Pw', edad=22, correo='old@duocuc.cl',
                              password='plano99', password2='plano99')
        for correo, pw, model in (('leo@profesor.duoc.cl', 'viejo123', profesor),
                                  ('old@duocuc.cl', 'plano99', alumno)):
            r = self.c.post(LOGIN, {'correo': correo, 'password': pw}, format='json')
            self.assertEqual(r.status_code, 200)
            obj = model.objects.get(correo=correo)
            self.assertNotEqual(obj.password, pw)
            self.assertTrue(check_password(pw, obj.password))
            self.assertEqual(obj.password2, '')
            # second login works against the hash
            r = self.c.post(LOGIN, {'correo': correo, 'password': pw}, format='json')
            self.assertEqual(r.status_code, 200)

    def test_login_wrong_password_401(self):
        r = self.c.post(LOGIN, {'correo': 'ana@duocuc.cl', 'password': 'mala'}, format='json')
        self.assertEqual(r.status_code, 401)
        self.assertIn('error', r.data)
        r = self.c.post(LOGIN, {'correo': 'nadie@duocuc.cl', 'password': 'secreto1'}, format='json')
        self.assertEqual(r.status_code, 401)

    def test_correo_existe(self):
        r = self.c.post(EXISTE, {'correo': ' ANA@duocuc.cl '}, format='json')
        self.assertEqual((r.status_code, r.data), (200, {'existe': True}))
        r = self.c.post(EXISTE, {'correo': 'no@duocuc.cl'}, format='json')
        self.assertEqual((r.status_code, r.data), (200, {'existe': False}))


class ResetTests(TestCase):
    def setUp(self):
        self.c = APIClient()
        self.c.post(REGISTRO, datos_registro(), format='json')

    def _pedir_codigo(self, correo='ana@duocuc.cl'):
        r = self.c.post(SOLICITAR, {'correo': correo}, format='json')
        self.assertEqual(r.status_code, 200)
        return r

    def _codigo(self):
        return re.search(r'\b(\d{6})\b', mail.outbox[-1].body).group(1)

    def test_solicitar_y_confirmar(self):
        self._pedir_codigo()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['ana@duocuc.cl'])
        code = self._codigo()
        self.assertFalse(PasswordResetCode.objects.filter(code_hash=code).exists())
        r = self.c.post(CONFIRMAR, {'correo': 'ana@duocuc.cl', 'codigo': code,
                                    'password': 'nueva123'}, format='json')
        self.assertEqual(r.status_code, 200)
        r = self.c.post(LOGIN, {'correo': 'ana@duocuc.cl', 'password': 'nueva123'}, format='json')
        self.assertEqual(r.status_code, 200)
        r = self.c.post(LOGIN, {'correo': 'ana@duocuc.cl', 'password': 'secreto1'}, format='json')
        self.assertEqual(r.status_code, 401)
        # code is single use
        r = self.c.post(CONFIRMAR, {'correo': 'ana@duocuc.cl', 'codigo': code,
                                    'password': 'otra1234'}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_solicitar_correo_inexistente_responde_igual_sin_enviar(self):
        r1 = self._pedir_codigo('nadie@duocuc.cl')
        r2 = self._pedir_codigo('ana@duocuc.cl')
        self.assertEqual(r1.data, r2.data)
        self.assertEqual(len(mail.outbox), 1)

    def test_codigo_incorrecto_y_limite_de_intentos(self):
        self._pedir_codigo()
        good = self._codigo()
        bad = '000000' if good != '000000' else '111111'
        for _ in range(5):
            r = self.c.post(CONFIRMAR, {'correo': 'ana@duocuc.cl', 'codigo': bad,
                                        'password': 'nueva123'}, format='json')
            self.assertEqual(r.status_code, 400)
        # even the right code is rejected after too many attempts
        r = self.c.post(CONFIRMAR, {'correo': 'ana@duocuc.cl', 'codigo': good,
                                    'password': 'nueva123'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertTrue(check_password('secreto1', alumno.objects.get().password))

    def test_codigo_vencido(self):
        self._pedir_codigo()
        code = self._codigo()
        PasswordResetCode.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
        r = self.c.post(CONFIRMAR, {'correo': 'ana@duocuc.cl', 'codigo': code,
                                    'password': 'nueva123'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertTrue(check_password('secreto1', alumno.objects.get().password))

    def test_password_nueva_corta(self):
        self._pedir_codigo()
        r = self.c.post(CONFIRMAR, {'correo': 'ana@duocuc.cl', 'codigo': self._codigo(),
                                    'password': '123'}, format='json')
        self.assertEqual(r.status_code, 400)


def bearer(tipo, uid):
    return {'HTTP_AUTHORIZATION': 'Bearer ' + make_token(tipo, uid)}


class ListadosTests(TestCase):
    def setUp(self):
        self.c = APIClient()
        self.c.credentials(**bearer('profesor', 1))

    def test_listados_nunca_exponen_passwords(self):
        a = alumno.objects.create(nombre='A', apellido='B', edad=20, correo='a@duocuc.cl',
                                  password='x' * 20, password2='x' * 20)
        profesor.objects.create(nombre='P', apellido='Q', edad=40, curso='C',
                                correo='p@profesor.duoc.cl', password='y' * 20, password2='y' * 20)
        for url in ('/api/alumno/', '/api/profesor/'):
            r = self.c.get(url)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(len(r.data), 1)
            self.assertNotIn('password', r.data[0])
            self.assertNotIn('password2', r.data[0])
        self.assertEqual(self.c.get('/api/alumno/').data[0]['id'], a.id)

    def test_post_alumno_hashea_password(self):
        r = self.c.post('/api/alumno/', {'nombre': 'N', 'apellido': 'M', 'edad': 20,
                                          'correo': 'N@duocuc.cl', 'password': 'abc12345'}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertNotIn('password', r.data)
        a = alumno.objects.get()
        self.assertTrue(check_password('abc12345', a.password))
        self.assertEqual(a.correo, 'n@duocuc.cl')

    def test_delete_alumno_requires_professor_token(self):
        a = alumno.objects.create(nombre='A', apellido='B', edad=20, correo='a@duocuc.cl', password='p')
        url = f'/api/alumno/{a.id}/'
        anon = APIClient()
        self.assertEqual(anon.delete(url).status_code, 401)
        self.assertEqual(anon.delete(url, HTTP_AUTHORIZATION='Bearer basura').status_code, 401)
        self.assertEqual(anon.delete(url, **bearer('alumno', a.id)).status_code, 403)
        self.assertTrue(alumno.objects.exists())
        auth = {'HTTP_AUTHORIZATION': 'Bearer ' + make_token('profesor', 1)}
        self.assertEqual(self.c.delete(url, **auth).status_code, 204)
        self.assertFalse(alumno.objects.exists())
        self.assertEqual(self.c.delete(url, **auth).status_code, 404)  # DRF JSON 404

    def test_crear_profesor_y_materia_requiere_token_de_profesor(self):
        prof = {'nombre': 'P', 'apellido': 'Q', 'edad': 40, 'correo': 'nuevo@profesor.duoc.cl',
                'curso': 'X', 'password': 'abc12345', 'password2': 'abc12345'}
        mat = {'nombre': 'Calculo', 'correo_profe': 'nuevo@profesor.duoc.cl',
               'totalClases': 10, 'duracion_en_min': 90}
        alu = bearer('alumno', 1)['HTTP_AUTHORIZATION']
        pro = bearer('profesor', 1)['HTTP_AUTHORIZATION']
        anon = APIClient()
        for url, datos in (('/api/profesor/', prof), ('/api/materias/', mat)):
            self.assertEqual(anon.post(url, datos, format='json').status_code, 401)
            self.assertEqual(anon.post(url, datos, format='json', HTTP_AUTHORIZATION=alu).status_code, 403)
            # Listing needs a login but any role will do.
            self.assertEqual(anon.get(url).status_code, 401)
            self.assertEqual(anon.get(url, HTTP_AUTHORIZATION=alu).status_code, 200)
        self.assertFalse(profesor.objects.exists())
        self.assertFalse(materias.objects.exists())
        self.assertEqual(anon.post('/api/profesor/', prof, format='json', HTTP_AUTHORIZATION=pro).status_code, 201)
        self.assertEqual(anon.post('/api/materias/', mat, format='json', HTTP_AUTHORIZATION=pro).status_code, 201)
        self.assertTrue(check_password('abc12345', profesor.objects.get().password))

    def test_guardar_alumno_removido(self):
        with self.assertRaises(Resolver404):
            resolve('/api/guardar-alumno/')


def todas_las_rutas():
    """URL of every non-auth route declared in API/urls.py (suffix variants excluded)."""
    from django.urls import reverse
    from . import urls
    muestras = {'pk': 1, 'email': 'a@duocuc.cl'}
    vistos = []
    for p in urls.urlpatterns:
        if p.name.startswith('auth-') or 'format' in p.pattern.regex.groupindex:
            continue
        url = reverse(p.name, kwargs={k: v for k, v in muestras.items() if k in p.pattern.regex.groupindex})
        if url not in vistos:
            vistos.append(url)
    return vistos


class DenegadoPorDefectoTests(TestCase):
    METODOS = ('get', 'post', 'put', 'patch', 'delete')

    def test_la_tabla_cubre_todas_las_rutas(self):
        urls = set(todas_las_rutas())
        for esperada in ('/api/usuario/', '/api/alumno/', '/api/materias/', '/api/profesor/',
                         '/api/asistencias/', '/api/incrementar_asistencia/', '/api/alumno/pdf/',
                         '/api/alumno/1/', '/api/asistencias_por_materia/',
                         '/api/alumno-id/a@duocuc.cl/'):
            self.assertIn(esperada, urls)

    def test_sin_token_o_token_basura_o_vencido_es_401(self):
        c = APIClient()
        vencido = make_token('profesor', 1)
        cabeceras = [{}, {'HTTP_AUTHORIZATION': 'Bearer basura'}, {'HTTP_AUTHORIZATION': 'Basic abc'},
                     {'HTTP_AUTHORIZATION': 'Bearer ' + vencido + 'x'}]
        for url in todas_las_rutas() + ['/api/auth/yo/']:
            for metodo in self.METODOS:
                for h in cabeceras:
                    r = getattr(c, metodo)(url, **h)
                    self.assertEqual(r.status_code, 401, f'{metodo.upper()} {url} {h}')
                    self.assertIn('error', r.data)
                    self.assertEqual(r['WWW-Authenticate'], 'Bearer')
        with patch('API.auth_views.TOKEN_MAX_AGE', -1):
            for url in todas_las_rutas() + ['/api/auth/yo/']:
                r = c.get(url, HTTP_AUTHORIZATION='Bearer ' + vencido)
                self.assertEqual(r.status_code, 401, url)

    def test_alumno_recibe_403_en_rutas_solo_profesor(self):
        c = APIClient()
        c.credentials(**bearer('alumno', 1))
        solo_profesor = [
            ('get', '/api/usuario/'), ('post', '/api/usuario/'), ('get', '/api/alumno/'),
            ('post', '/api/alumno/'), ('delete', '/api/alumno/1/'), ('post', '/api/profesor/'),
            ('post', '/api/materias/'), ('post', '/api/asistencias/'),
            ('post', '/api/incrementar_asistencia/'), ('get', '/api/alumno/pdf/'),
        ]
        for metodo, url in solo_profesor:
            r = getattr(c, metodo)(url)
            self.assertEqual(r.status_code, 403, f'{metodo} {url}')
            self.assertEqual(r.data, {'error': 'No autorizado.'})

    def test_profesor_accede_a_todo(self):
        c = APIClient()
        c.credentials(**bearer('profesor', 1))
        for url in ('/api/usuario/', '/api/alumno/', '/api/materias/', '/api/profesor/',
                    '/api/asistencias/', '/api/alumno/pdf/', '/api/asistencias_por_materia/'):
            self.assertEqual(c.get(url).status_code, 200, url)

    def test_post_alumno_ya_no_es_publico(self):
        datos = {'nombre': 'N', 'apellido': 'M', 'edad': 20, 'correo': 'n@duocuc.cl', 'password': 'abc12345'}
        self.assertEqual(APIClient().post('/api/alumno/', datos, format='json').status_code, 401)
        self.assertFalse(alumno.objects.exists())

    def test_endpoints_auth_siguen_publicos(self):
        c = APIClient()
        for url in (REGISTRO, EXISTE, SOLICITAR, CONFIRMAR):
            self.assertNotIn(c.post(url, {}, format='json').status_code, (401, 403), url)
        # login answers 401 only for bad credentials, not for a missing token
        r = c.post(LOGIN, {}, format='json')
        self.assertEqual(r.data, {'error': 'Correo o contraseña incorrectos.'})
        # a broken token must not block a public endpoint either
        r = c.post(EXISTE, {'correo': 'x@duocuc.cl'}, format='json', HTTP_AUTHORIZATION='Bearer basura')
        self.assertEqual(r.status_code, 200)


class AlumnoScopeTests(TestCase):
    def setUp(self):
        self.ana = alumno.objects.create(nombre='Ana', apellido='A', edad=20, correo='ana@duocuc.cl', password='p')
        self.beto = alumno.objects.create(nombre='Beto', apellido='B', edad=21, correo='beto@duocuc.cl', password='p')
        self.mat = materias.objects.create(nombre='Calculo', correo_profe='p@profesor.duoc.cl',
                                           totalClases=10, duracion_en_min=90)
        for a in (self.ana, self.beto):
            Asistencia.objects.create(alumno=a, nombre=self.mat, fecha='2024-01-01', presente=True)
        self.c = APIClient()
        self.c.credentials(**bearer('alumno', self.ana.id))

    def test_asistencias_solo_las_propias(self):
        r = self.c.get(f'/api/asistencias/?alumno={self.ana.id}')
        self.assertEqual(r.status_code, 200)
        self.assertEqual([x['alumno'] for x in r.data], [self.ana.id])
        self.assertEqual(self.c.get(f'/api/asistencias/?alumno={self.beto.id}').status_code, 403)
        r = self.c.get('/api/asistencias/')
        self.assertEqual([x['alumno'] for x in r.data], [self.ana.id])

    def test_profesor_ve_asistencias_de_cualquiera(self):
        p = APIClient()
        p.credentials(**bearer('profesor', 1))
        self.assertEqual(len(p.get('/api/asistencias/').data), 2)
        self.assertEqual(len(p.get(f'/api/asistencias/?alumno={self.beto.id}').data), 1)

    def test_alumno_id_solo_el_propio(self):
        r = self.c.get('/api/alumno-id/ANA@duocuc.cl/')
        self.assertEqual((r.status_code, r.data), (200, {'alumnoId': self.ana.id}))
        self.assertEqual(self.c.get('/api/alumno-id/beto@duocuc.cl/').status_code, 403)
        self.assertEqual(self.c.get('/api/alumno-id/nadie@duocuc.cl/').status_code, 403)
        p = APIClient()
        p.credentials(**bearer('profesor', 1))
        self.assertEqual(p.get('/api/alumno-id/beto@duocuc.cl/').data, {'alumnoId': self.beto.id})
        self.assertEqual(p.get('/api/alumno-id/nadie@duocuc.cl/').status_code, 404)

    def test_asistencias_por_materia_filtrado_para_alumno(self):
        r = self.c.get('/api/asistencias_por_materia/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual([x['alumno'] for x in r.data[0]['asistencias']], [self.ana.id])
        self.assertEqual(set(r.data[0]), {'id', 'nombre', 'asistencias'})
        p = APIClient()
        p.credentials(**bearer('profesor', 1))
        self.assertEqual(len(p.get('/api/asistencias_por_materia/').data[0]['asistencias']), 2)


class YoTests(TestCase):
    def test_yo_para_ambos_roles(self):
        a = alumno.objects.create(nombre='Ana', apellido='A', edad=20, correo='ana@duocuc.cl', password='p')
        p = profesor.objects.create(nombre='Pía', apellido='V', edad=40, curso='X',
                                    correo='pia@profesor.duoc.cl', password='p')
        c = APIClient()
        r = c.get('/api/auth/yo/', **bearer('alumno', a.id))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['tipo'], 'alumno')
        self.assertEqual(r.data['usuario']['correo'], 'ana@duocuc.cl')
        self.assertNotIn('password', r.data['usuario'])
        r = c.get('/api/auth/yo/', **bearer('profesor', p.id))
        self.assertEqual((r.status_code, r.data['tipo']), (200, 'profesor'))
        self.assertEqual(r.data['usuario']['curso'], 'X')

    def test_yo_con_usuario_borrado_es_401(self):
        self.assertEqual(APIClient().get('/api/auth/yo/', **bearer('alumno', 999)).status_code, 401)

    def test_token_mismo_formato_que_login(self):
        APIClient().post(REGISTRO, datos_registro(), format='json')
        tok = APIClient().post(LOGIN, {'correo': 'ana@duocuc.cl', 'password': 'secreto1'}, format='json').data['token']
        r = APIClient().get('/api/auth/yo/', HTTP_AUTHORIZATION='Bearer ' + tok)
        self.assertEqual(r.status_code, 200)


class SeedDemoTests(TestCase):
    def test_seed_demo_if_empty_is_idempotent(self):
        call_command('seed_demo', '--if-empty', stdout=StringIO())
        counts = (profesor.objects.count(), alumno.objects.count(),
                  materias.objects.count(), Asistencia.objects.count())
        self.assertEqual(counts[:3], (2, 4, 3))
        self.assertGreater(counts[3], 0)
        call_command('seed_demo', '--if-empty', stdout=StringIO())
        self.assertEqual(counts, (profesor.objects.count(), alumno.objects.count(),
                                  materias.objects.count(), Asistencia.objects.count()))
        p = profesor.objects.get(correo='profesor@profesor.duoc.cl')
        self.assertTrue(check_password('demo1234', p.password))
        self.assertTrue(all(a.correo.endswith('@duocuc.cl') for a in alumno.objects.all()))
        self.assertTrue(set(materias.objects.values_list('correo_profe', flat=True))
                        <= set(profesor.objects.values_list('correo', flat=True)))

    def test_seed_demo_skips_when_any_data_exists(self):
        alumno.objects.create(nombre='A', apellido='B', edad=20, correo='a@duocuc.cl', password='p')
        call_command('seed_demo', '--if-empty', stdout=StringIO())
        self.assertEqual(profesor.objects.count(), 0)


class InternalHostTests(TestCase):
    """nginx proxies /api/ with the internal Host `registrapp-api`; it must always be accepted."""

    def test_internal_host_is_accepted(self):
        response = self.client.post(
            '/api/auth/login/', {'correo': 'x@duocuc.cl', 'password': 'x'},
            content_type='application/json', HTTP_HOST='registrapp-api',
        )
        self.assertEqual(response.status_code, 401)

    def test_unknown_host_is_still_rejected(self):
        response = self.client.get('/api/auth/yo/', HTTP_HOST='evil.example.com')
        self.assertEqual(response.status_code, 400)


class AsistenciaQRTests(TestCase):
    """The teacher's QR carries a signed token; scanning it marks the student present."""

    def setUp(self):
        self.prof = profesor.objects.create(nombre='Pro', apellido='Fe', edad=40, curso='C',
                                            correo='p@profesor.duoc.cl', password='x', password2='')
        self.otro = profesor.objects.create(nombre='Otro', apellido='Fe', edad=40, curso='C',
                                            correo='o@profesor.duoc.cl', password='x', password2='')
        self.ana = alumno.objects.create(nombre='Ana', apellido='A', edad=20, correo='ana@duocuc.cl', password='p')
        self.beto = alumno.objects.create(nombre='Beto', apellido='B', edad=21, correo='beto@duocuc.cl', password='p')
        self.mat = materias.objects.create(nombre='Calculo', correo_profe='P@profesor.duoc.cl',
                                           totalClases=10, duracion_en_min=90)
        self.profe = APIClient()
        self.profe.credentials(**bearer('profesor', self.prof.id))
        self.otro_profe = APIClient()
        self.otro_profe.credentials(**bearer('profesor', self.otro.id))
        self.alumna = APIClient()
        self.alumna.credentials(**bearer('alumno', self.ana.id))

    def _qr(self):
        r = self.profe.post('/api/qr/', {'materia': self.mat.id}, format='json')
        self.assertEqual(r.status_code, 200)
        return r.data['token']

    def test_el_profesor_obtiene_un_qr_de_su_curso(self):
        r = self.profe.post('/api/qr/', {'materia': self.mat.id}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['materia'], 'Calculo')
        self.assertEqual(r.data['expira_en'], 330)
        self.assertTrue(r.data['token'])

    def test_no_se_emite_qr_de_un_curso_ajeno_o_inexistente(self):
        self.assertEqual(self.otro_profe.post('/api/qr/', {'materia': self.mat.id}, format='json').status_code, 404)
        self.assertEqual(self.profe.post('/api/qr/', {'materia': 999}, format='json').status_code, 404)
        self.assertEqual(self.profe.post('/api/qr/', {'materia': 'x'}, format='json').status_code, 404)
        self.assertEqual(self.profe.post('/api/qr/', {}, format='json').status_code, 404)

    def test_el_listado_de_materias_trae_el_id_que_usa_la_app_para_pedir_el_qr(self):
        r = self.profe.get('/api/materias/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual([m['id'] for m in r.data], [self.mat.id])

    def test_un_alumno_no_puede_emitir_qr(self):
        self.assertEqual(self.alumna.post('/api/qr/', {'materia': self.mat.id}, format='json').status_code, 403)

    def test_escanear_marca_presente_y_el_profesor_lo_ve(self):
        r = self.alumna.post('/api/asistencias/marcar/', {'token': self._qr()}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, {'materia': 'Calculo', 'ya_registrada': False})
        fila = Asistencia.objects.get()
        self.assertEqual((fila.alumno_id, fila.nombre_id, fila.presente), (self.ana.id, self.mat.id, True))
        r = self.profe.get(f'/api/asistencias/presentes/?materia={self.mat.id}')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, {'alumnos': [self.ana.id]})

    def test_escanear_dos_veces_no_duplica(self):
        token = self._qr()
        self.alumna.post('/api/asistencias/marcar/', {'token': token}, format='json')
        r = self.alumna.post('/api/asistencias/marcar/', {'token': token}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data['ya_registrada'])
        self.assertEqual(Asistencia.objects.count(), 1)

    def test_qr_alterado_o_basura_es_rechazado(self):
        for token in (self._qr() + 'x', 'basura', '', None, 123):
            r = self.alumna.post('/api/asistencias/marcar/', {'token': token}, format='json')
            self.assertEqual(r.status_code, 400, token)
            self.assertIn('error', r.data)
        self.assertEqual(self.alumna.post('/api/asistencias/marcar/', {}, format='json').status_code, 400)
        self.assertEqual(Asistencia.objects.count(), 0)

    def test_un_token_de_sesion_no_sirve_como_qr(self):
        sesion = make_token('alumno', self.ana.id)
        r = self.alumna.post('/api/asistencias/marcar/', {'token': sesion}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Asistencia.objects.count(), 0)

    def test_qr_vencido_es_rechazado(self):
        token = self._qr()
        with patch('django.core.signing.time.time', return_value=time.time() + 331):
            r = self.alumna.post('/api/asistencias/marcar/', {'token': token}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('venció', r.data['error'])
        self.assertEqual(Asistencia.objects.count(), 0)
        with patch('django.core.signing.time.time', return_value=time.time() + 300):
            self.assertEqual(
                self.alumna.post('/api/asistencias/marcar/', {'token': token}, format='json').status_code, 200)

    def test_curso_borrado_responde_404(self):
        token = self._qr()
        self.mat.delete()
        self.assertEqual(self.alumna.post('/api/asistencias/marcar/', {'token': token}, format='json').status_code, 404)

    def test_solo_un_alumno_puede_marcar(self):
        token = self._qr()
        self.assertEqual(self.profe.post('/api/asistencias/marcar/', {'token': token}, format='json').status_code, 403)
        self.assertEqual(APIClient().post('/api/asistencias/marcar/', {'token': token}, format='json').status_code, 401)

    def test_un_alumno_borrado_no_puede_marcar(self):
        token = self._qr()
        self.ana.delete()
        r = self.alumna.post('/api/asistencias/marcar/', {'token': token}, format='json')
        self.assertEqual(r.status_code, 401)

    def test_presentes_solo_hoy_y_solo_del_curso_del_profesor(self):
        Asistencia.objects.create(alumno=self.beto, nombre=self.mat, presente=True)
        Asistencia.objects.filter(alumno=self.beto).update(fecha='2024-01-01')
        Asistencia.objects.create(alumno=self.ana, nombre=self.mat, presente=False)
        url = f'/api/asistencias/presentes/?materia={self.mat.id}'
        self.assertEqual(self.profe.get(url).data, {'alumnos': []})
        self.assertEqual(self.otro_profe.get(url).status_code, 404)
        self.assertEqual(self.alumna.get(url).status_code, 403)
        self.assertEqual(self.profe.get('/api/asistencias/presentes/').status_code, 404)

    def test_confirmar_la_lista_no_duplica_a_quien_ya_escaneo(self):
        self.alumna.post('/api/asistencias/marcar/', {'token': self._qr()}, format='json')
        datos = {'alumno': self.ana.id, 'materia': self.mat.id, 'presente': True,
                 'fecha': '2024-05-05T10:00:00.000Z'}
        r = self.profe.post('/api/asistencias/', datos, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Asistencia.objects.count(), 1)
        datos['alumno'] = self.beto.id
        self.assertEqual(self.profe.post('/api/asistencias/', datos, format='json').status_code, 201)
        self.assertEqual(Asistencia.objects.filter(presente=True).count(), 2)

    def test_confirmar_con_un_curso_ajeno_es_404(self):
        datos = {'alumno': self.ana.id, 'materia': self.mat.id, 'presente': True}
        self.assertEqual(self.otro_profe.post('/api/asistencias/', datos, format='json').status_code, 404)
        self.assertEqual(Asistencia.objects.count(), 0)


class AsistenciasPorMateriaTests(TestCase):
    """What the student's "días de asistencia" screen reads."""

    def setUp(self):
        self.ana = alumno.objects.create(nombre='Ana', apellido='A', edad=20, correo='ana@duocuc.cl', password='p')
        self.mat = materias.objects.create(nombre='Calculo', correo_profe='p@profesor.duoc.cl',
                                           totalClases=10, duracion_en_min=90)
        self.c = APIClient()
        self.c.credentials(**bearer('alumno', self.ana.id))

    def _filas(self):
        r = self.c.get('/api/asistencias_por_materia/')
        self.assertEqual(r.status_code, 200)
        return next(m for m in r.data if m['id'] == self.mat.id)['asistencias']

    def test_cuenta_los_dias_presentes_y_usa_la_clave_alumno(self):
        for dia in ('2024-01-01', '2024-01-02'):
            Asistencia.objects.create(alumno=self.ana, nombre=self.mat, presente=True)
            Asistencia.objects.filter(alumno=self.ana, fecha__gt='2024-12-31').update(fecha=dia)
        self.assertEqual(self._filas(), [{'alumno': self.ana.id, 'nombre': 'Ana A', 'asistencia': 2}])

    def test_los_dias_ausente_no_cuentan(self):
        Asistencia.objects.create(alumno=self.ana, nombre=self.mat, presente=False)
        self.assertEqual(self._filas(), [])
        Asistencia.objects.create(alumno=self.ana, nombre=self.mat, presente=True)
        self.assertEqual([f['asistencia'] for f in self._filas()], [1])

    def test_escanear_se_refleja_en_los_dias_del_alumno(self):
        prof = profesor.objects.create(nombre='P', apellido='F', edad=40, curso='C',
                                       correo='p@profesor.duoc.cl', password='x', password2='')
        profe = APIClient()
        profe.credentials(**bearer('profesor', prof.id))
        token = profe.post('/api/qr/', {'materia': self.mat.id}, format='json').data['token']
        self.assertEqual(self._filas(), [])
        self.assertEqual(self.c.post('/api/asistencias/marcar/', {'token': token}, format='json').status_code, 200)
        self.assertEqual([f['asistencia'] for f in self._filas()], [1])
