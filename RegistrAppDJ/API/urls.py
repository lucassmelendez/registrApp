from django.urls import re_path as url
from .views import *
from rest_framework.urlpatterns import format_suffix_patterns
from django.urls import path
from . import views, auth_views, asistencia_qr
from .views import (
    UsuarioViewSet,
    AlumnoViewSet,
    MateriasViewSet,
    ProfesorViewSet,
    IncrementarAsistenciaView,
    AlumnoDetailView,
    generar_pdf_alumnos,
    asistencias_por_materia,
)

urlpatterns = [
    path('api/usuario/', UsuarioViewSet.as_view(), name='usuario-list'),
    path('api/alumno/', AlumnoViewSet.as_view(), name='alumno-list'),
    path('api/materias/', MateriasViewSet.as_view(), name='materias-list'),
    path('api/profesor/', ProfesorViewSet.as_view(), name='profesor-list'),
    path('api/qr/', asistencia_qr.emitir_qr, name='qr-emitir'),
    path('api/asistencias/marcar/', asistencia_qr.marcar_asistencia, name='asistencia-marcar'),
    path('api/asistencias/presentes/', asistencia_qr.presentes, name='asistencia-presentes'),
    path('api/asistencias/', AsistenciaListView.as_view(), name='asistencia-list'),
    path('api/incrementar_asistencia/', IncrementarAsistenciaView.as_view(), name='incrementar-asistencia'),
    url(r'^api/alumno/pdf/$', generar_pdf_alumnos, name='generar-pdf-alumnos'),
    path('api/alumno/<int:pk>/', AlumnoDetailView.as_view(), name='alumno-detail'),
    path('api/auth/yo/', auth_views.yo, name='auth-yo'),
    path('api/auth/registro/', auth_views.registro, name='auth-registro'),
    path('api/auth/login/', auth_views.login, name='auth-login'),
    path('api/auth/correo-existe/', auth_views.correo_existe, name='auth-correo-existe'),
    path('api/auth/restablecer/solicitar/', auth_views.restablecer_solicitar, name='auth-restablecer-solicitar'),
    path('api/auth/restablecer/confirmar/', auth_views.restablecer_confirmar, name='auth-restablecer-confirmar'),
    path('api/asistencias_por_materia/', asistencias_por_materia, name='asistencias_por_materia'),
    path('api/alumno-id/<str:email>/', views.get_alumno_id, name='get_alumno_id'),
]

urlpatterns = format_suffix_patterns(urlpatterns)
