import re
from datetime import timedelta
from io import StringIO

from django.contrib.auth.hashers import check_password
from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.urls import Resolver404, resolve
from django.utils import timezone
from rest_framework.test import APIClient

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


class ListadosTests(TestCase):
    def setUp(self):
        self.c = APIClient()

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
        from .auth_views import make_token
        a = alumno.objects.create(nombre='A', apellido='B', edad=20, correo='a@duocuc.cl', password='p')
        url = f'/api/alumno/{a.id}/'
        self.assertEqual(self.c.delete(url).status_code, 403)
        self.assertEqual(self.c.delete(url, HTTP_AUTHORIZATION='Bearer basura').status_code, 403)
        self.assertEqual(self.c.delete(url, HTTP_AUTHORIZATION='Bearer ' + make_token('alumno', a.id)).status_code, 403)
        self.assertTrue(alumno.objects.exists())
        auth = {'HTTP_AUTHORIZATION': 'Bearer ' + make_token('profesor', 1)}
        self.assertEqual(self.c.delete(url, **auth).status_code, 204)
        self.assertFalse(alumno.objects.exists())
        self.assertEqual(self.c.delete(url, **auth).status_code, 404)  # DRF JSON 404

    def test_crear_profesor_y_materia_requiere_token_de_profesor(self):
        from .auth_views import make_token
        prof = {'nombre': 'P', 'apellido': 'Q', 'edad': 40, 'correo': 'nuevo@profesor.duoc.cl',
                'curso': 'X', 'password': 'abc12345', 'password2': 'abc12345'}
        mat = {'nombre': 'Calculo', 'correo_profe': 'nuevo@profesor.duoc.cl',
               'totalClases': 10, 'duracion_en_min': 90}
        alu = 'Bearer ' + make_token('alumno', 1)
        pro = 'Bearer ' + make_token('profesor', 1)
        for url, datos in (('/api/profesor/', prof), ('/api/materias/', mat)):
            self.assertEqual(self.c.post(url, datos, format='json').status_code, 403)
            self.assertEqual(self.c.post(url, datos, format='json', HTTP_AUTHORIZATION=alu).status_code, 403)
            # Listing stays public: the app reads it before logging in.
            self.assertEqual(self.c.get(url).status_code, 200)
        self.assertFalse(profesor.objects.exists())
        self.assertFalse(materias.objects.exists())
        self.assertEqual(self.c.post('/api/profesor/', prof, format='json', HTTP_AUTHORIZATION=pro).status_code, 201)
        self.assertEqual(self.c.post('/api/materias/', mat, format='json', HTTP_AUTHORIZATION=pro).status_code, 201)
        self.assertTrue(check_password('abc12345', profesor.objects.get().password))

    def test_guardar_alumno_removido(self):
        with self.assertRaises(Resolver404):
            resolve('/api/guardar-alumno/')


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
