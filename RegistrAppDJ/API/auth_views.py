"""Auth endpoints that replace the former Firebase flows (no serializers import: kept cycle-free)."""
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import (
    check_password,
    identify_hasher,
    make_password,
)
from django.core import signing
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .permissions import IsLoggedIn
from .models import PasswordResetCode, alumno, profesor

MIN_PASSWORD_LENGTH = 6
RESET_CODE_TTL_MINUTES = 15
RESET_MAX_ATTEMPTS = 5
GENERIC_RESET_MESSAGE = (
    'Si el correo está registrado, te enviamos un código para restablecer tu contraseña.'
)


def normalizar_correo(correo) -> str:
    return str(correo or '').strip().lower()


def hash_password(raw: str) -> str:
    return make_password(raw)


def is_hashed(value: str) -> bool:
    try:
        identify_hasher(value)
        return True
    except ValueError:
        return False


def verify_password(raw: str, stored: str) -> bool:
    """True when raw matches stored; accepts legacy plaintext values."""
    if not stored or not raw:
        return False
    if is_hashed(stored):
        return check_password(raw, stored)
    return secrets.compare_digest(raw.encode(), stored.encode())


def _find_user(correo: str):
    """Return (tipo, instance) for the first alumno/profesor with that correo (case-insensitive)."""
    obj = alumno.objects.filter(correo__iexact=correo).first()
    if obj:
        return 'alumno', obj
    obj = profesor.objects.filter(correo__iexact=correo).first()
    if obj:
        return 'profesor', obj
    return None, None


TOKEN_SALT = 'registrapp-auth'
TOKEN_MAX_AGE = settings.TOKEN_MAX_AGE  # seconds


def make_token(tipo: str, user_id: int) -> str:
    return signing.dumps({'tipo': tipo, 'id': user_id}, salt=TOKEN_SALT)


def read_token(request):
    """Return the token payload from 'Authorization: Bearer <token>', or None."""
    header = request.META.get('HTTP_AUTHORIZATION', '')
    if not header.startswith('Bearer '):
        return None
    try:
        return signing.loads(header[7:], salt=TOKEN_SALT, max_age=TOKEN_MAX_AGE)
    except signing.BadSignature:
        return None


def _usuario_payload(tipo: str, obj) -> dict:
    data = {
        'id': obj.id,
        'nombre': obj.nombre,
        'apellido': obj.apellido,
        'edad': obj.edad,
        'correo': obj.correo,
    }
    if tipo == 'alumno':
        data['asistencia'] = obj.asistencia
    else:
        data['curso'] = obj.curso
    return data


def _err(msg, code=status.HTTP_400_BAD_REQUEST):
    return Response({'error': msg}, status=code)


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def registro(request):
    d = request.data
    nombre = str(d.get('nombre') or '').strip()
    apellido = str(d.get('apellido') or '').strip()
    correo = normalizar_correo(d.get('correo'))
    password = d.get('password')
    password2 = d.get('password2')
    try:
        edad = int(d.get('edad'))
    except (TypeError, ValueError):
        return _err('La edad debe ser un número.')
    if not nombre or not apellido or not correo:
        return _err('Nombre, apellido y correo son obligatorios.')
    try:
        validate_email(correo)
    except ValidationError:
        return _err('Ingrese un correo válido.')
    if edad < 0 or edad > 150:
        return _err('La edad no es válida.')
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        return _err(f'La contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres.')
    if password != password2:
        return _err('Las contraseñas no coinciden.')
    if _find_user(correo)[0]:
        return _err('El correo ya está registrado.')
    nuevo = alumno.objects.create(
        nombre=nombre, apellido=apellido, edad=edad, correo=correo,
        password=hash_password(password), password2='',
    )
    return Response(
        {'mensaje': 'Alumno registrado correctamente.', 'usuario': _usuario_payload('alumno', nuevo)},
        status=status.HTTP_201_CREATED,
    )


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def login(request):
    correo = normalizar_correo(request.data.get('correo'))
    password = request.data.get('password')
    invalid = _err('Correo o contraseña incorrectos.', status.HTTP_401_UNAUTHORIZED)
    if not correo or not isinstance(password, str):
        return invalid
    for modelo, tipo in ((alumno, 'alumno'), (profesor, 'profesor')):
        for obj in modelo.objects.filter(correo__iexact=correo):
            if verify_password(password, obj.password):
                if not is_hashed(obj.password):
                    obj.password = hash_password(password)
                    obj.password2 = ''
                    obj.save(update_fields=['password', 'password2'])
                return Response({'tipo': tipo, 'usuario': _usuario_payload(tipo, obj), 'token': make_token(tipo, obj.id)})
    return invalid


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def correo_existe(request):
    correo = normalizar_correo(request.data.get('correo'))
    return Response({'existe': bool(correo) and _find_user(correo)[0] is not None})


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def restablecer_solicitar(request):
    correo = normalizar_correo(request.data.get('correo'))
    tipo, _obj = _find_user(correo) if correo else (None, None)
    if tipo:
        code = f'{secrets.randbelow(10**6):06d}'
        PasswordResetCode.objects.filter(correo=correo, used=False).update(used=True)
        PasswordResetCode.objects.create(
            correo=correo,
            code_hash=make_password(code),
            expires_at=timezone.now() + timedelta(minutes=RESET_CODE_TTL_MINUTES),
        )
        try:
            send_mail(
                'RegistrApp: código para restablecer tu contraseña',
                f'Tu código de verificación es: {code}\n\n'
                f'Vence en {RESET_CODE_TTL_MINUTES} minutos. '
                'Si no solicitaste este cambio, ignora este mensaje.',
                settings.DEFAULT_FROM_EMAIL,
                [correo],
                fail_silently=False,
            )
        except Exception:
            # Never reveal delivery problems (or existence) to the caller.
            pass
    return Response({'mensaje': GENERIC_RESET_MESSAGE})


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def restablecer_confirmar(request):
    correo = normalizar_correo(request.data.get('correo'))
    codigo = str(request.data.get('codigo') or '').strip()
    password = request.data.get('password')
    bad = _err('Código inválido o vencido.')
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        return _err(f'La contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres.')
    reset = (
        PasswordResetCode.objects.filter(correo=correo, used=False)
        .order_by('-created_at', '-id').first()
    )
    if not reset or reset.expires_at < timezone.now():
        return bad
    if not check_password(codigo, reset.code_hash):
        reset.attempts += 1
        if reset.attempts >= RESET_MAX_ATTEMPTS:
            reset.used = True
        reset.save(update_fields=['attempts', 'used'])
        return bad
    tipo, obj = _find_user(correo)
    if not tipo:
        return bad
    obj.password = hash_password(password)
    obj.password2 = ''
    obj.save(update_fields=['password', 'password2'])
    reset.used = True
    reset.save(update_fields=['used'])
    return Response({'mensaje': 'Contraseña actualizada correctamente.'})


@api_view(['GET'])
@permission_classes([IsLoggedIn])
def yo(request):
    """Current session: same payload as login, for any valid token."""
    tipo = request.user.tipo
    modelo = alumno if tipo == 'alumno' else profesor
    obj = modelo.objects.filter(id=request.user.id).first()
    if obj is None:
        return _err('Sesión inválida o vencida.', status.HTTP_401_UNAUTHORIZED)
    return Response({'tipo': tipo, 'usuario': _usuario_payload(tipo, obj)})
