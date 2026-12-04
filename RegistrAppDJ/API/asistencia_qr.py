"""QR codes signed by the server and attendance marked by scanning them."""
import datetime

from django.conf import settings
from django.core import signing
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import Asistencia, alumno, materias, profesor
from .permissions import IsAlumno, IsProfesor

QR_SALT = 'registrapp-qr'


def _error(mensaje, codigo=status.HTTP_400_BAD_REQUEST):
    return Response({'error': mensaje}, status=codigo)


def materia_del_profesor(user, materia_id):
    """The course `materia_id` if it belongs to the signed-in teacher, else None."""
    prof = profesor.objects.filter(id=user.id).first()
    try:
        materia_id = int(materia_id)
    except (TypeError, ValueError):
        return None
    if prof is None:
        return None
    return materias.objects.filter(id=materia_id, correo_profe__iexact=prof.correo).first()


def marcar_presente(alumno_id, materia):
    """Mark the student present in `materia` today. Returns True if it was already recorded."""
    hoy = datetime.date.today()
    existente = Asistencia.objects.filter(alumno_id=alumno_id, nombre=materia, fecha=hoy).first()
    if existente is None:
        Asistencia.objects.create(alumno_id=alumno_id, nombre=materia, presente=True)
        return False
    ya_presente = existente.presente
    if not ya_presente:
        existente.presente = True
        existente.save(update_fields=['presente'])
    return ya_presente


@api_view(['POST'])
@permission_classes([IsProfesor])
def emitir_qr(request):
    materia = materia_del_profesor(request.user, request.data.get('materia'))
    if materia is None:
        return _error('Curso no encontrado.', status.HTTP_404_NOT_FOUND)
    token = signing.dumps({'materia': materia.id}, salt=QR_SALT)
    return Response({'token': token, 'expira_en': settings.QR_MAX_AGE, 'materia': materia.nombre})


@api_view(['POST'])
@permission_classes([IsAlumno])
def marcar_asistencia(request):
    token = request.data.get('token')
    if not isinstance(token, str) or not token:
        return _error('Código QR no válido.')
    try:
        datos = signing.loads(token, salt=QR_SALT, max_age=settings.QR_MAX_AGE)
    except signing.SignatureExpired:
        return _error('El código QR venció. Pide al profesor que muestre uno nuevo.')
    except signing.BadSignature:
        return _error('Código QR no válido.')
    materia = materias.objects.filter(id=datos.get('materia')).first()
    if materia is None:
        return _error('Curso no encontrado.', status.HTTP_404_NOT_FOUND)
    if not alumno.objects.filter(id=request.user.id).exists():
        return _error('Sesión inválida o vencida.', status.HTTP_401_UNAUTHORIZED)
    ya_registrada = marcar_presente(request.user.id, materia)
    return Response({'materia': materia.nombre, 'ya_registrada': ya_registrada})


@api_view(['GET'])
@permission_classes([IsProfesor])
def presentes(request):
    materia = materia_del_profesor(request.user, request.query_params.get('materia'))
    if materia is None:
        return _error('Curso no encontrado.', status.HTTP_404_NOT_FOUND)
    ids = Asistencia.objects.filter(
        nombre=materia, fecha=datetime.date.today(), presente=True,
    ).values_list('alumno_id', flat=True)
    return Response({'alumnos': list(ids)})
