"""Seed fictitious demo data.

Every demo account (profesores and alumnos) uses the password ``demo1234``.
Use ``--if-empty`` to do nothing when any alumno/profesor/materia already exists.
"""
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction

from API.auth_views import hash_password, normalizar_correo
from API.models import Asistencia, alumno, materias, profesor

DEMO_PASSWORD = 'demo1234'

PROFESORES = [
    ('Carolina', 'Muñoz', 41, 'profesor@profesor.duoc.cl', 'Programación'),
    ('Rodrigo', 'Fuentes', 38, 'profesor2@profesor.duoc.cl', 'Bases de Datos'),
]
ALUMNOS = [
    ('Camila', 'Rojas', 20, 'camila.rojas@duocuc.cl'),
    ('Matías', 'Soto', 21, 'matias.soto@duocuc.cl'),
    ('Valentina', 'Pérez', 19, 'valentina.perez@duocuc.cl'),
    ('Sebastián', 'Araya', 22, 'sebastian.araya@duocuc.cl'),
]
MATERIAS = [
    ('Programación Móvil', 'profesor@profesor.duoc.cl', 4, 90),
    ('Ingeniería de Software', 'profesor@profesor.duoc.cl', 4, 90),
    ('Bases de Datos', 'profesor2@profesor.duoc.cl', 4, 120),
]


class Command(BaseCommand):
    help = 'Carga datos de demostración ficticios (contraseña de todos: demo1234).'

    def add_arguments(self, parser):
        parser.add_argument('--if-empty', action='store_true',
                            help='No hace nada si ya existen alumnos, profesores o materias.')

    @transaction.atomic
    def handle(self, *args, **options):
        if options['if_empty'] and (
            alumno.objects.exists() or profesor.objects.exists() or materias.objects.exists()
        ):
            self.stdout.write('Base de datos con datos: seed omitido.')
            return

        hashed = hash_password(DEMO_PASSWORD)
        for nombre, apellido, edad, correo, curso in PROFESORES:
            profesor.objects.create(
                nombre=nombre, apellido=apellido, edad=edad, curso=curso,
                correo=normalizar_correo(correo), password=hashed, password2='',
            )
        alumnos = [
            alumno.objects.create(
                nombre=n, apellido=a, edad=e, correo=normalizar_correo(c),
                password=hashed, password2='',
            )
            for n, a, e, c in ALUMNOS
        ]
        mats = [
            materias.objects.create(
                nombre=n, correo_profe=normalizar_correo(c), totalClases=t, duracion_en_min=d,
            )
            for n, c, t, d in MATERIAS
        ]
        for i, al in enumerate(alumnos):
            for j, mat in enumerate(mats[:2]):
                for k in range(2):
                    row = Asistencia.objects.create(
                        alumno=al, nombre=mat, presente=(i + j + k) % 4 != 0,
                    )
                    # fecha is auto_now_add: spread rows over past weeks
                    Asistencia.objects.filter(pk=row.pk).update(
                        fecha=date.today() - timedelta(days=7 * (k + 1))
                    )
            al.asistencia = Asistencia.objects.filter(alumno=al, presente=True).count()
            al.save(update_fields=['asistencia'])
        self.stdout.write(self.style.SUCCESS(
            f'Seed listo: {len(PROFESORES)} profesores, {len(alumnos)} alumnos, {len(mats)} materias '
            f'(contraseña: {DEMO_PASSWORD}).'
        ))
