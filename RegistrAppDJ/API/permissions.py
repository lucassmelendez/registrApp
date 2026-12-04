"""Token authentication and role permissions (deny-by-default API)."""
from rest_framework import exceptions
from rest_framework.permissions import SAFE_METHODS, BasePermission


NO_AUTORIZADO = 'No autorizado.'


class TokenUser:
    """Minimal user object built from a signed token payload."""
    is_authenticated = True
    is_anonymous = False

    def __init__(self, payload):
        self.tipo = payload.get('tipo')
        self.id = payload.get('id')
        self.pk = self.id

    @property
    def es_profesor(self):
        return self.tipo == 'profesor'


class BearerTokenAuthentication:
    """Authorization: Bearer <signed token> -> (TokenUser, payload)."""

    def authenticate(self, request):
        header = request.META.get('HTTP_AUTHORIZATION', '')
        if not header:
            raise exceptions.NotAuthenticated('Se requiere iniciar sesión.')
        from .auth_views import read_token  # lazy: auth_views imports this module
        payload = read_token(request)
        if not payload or payload.get('tipo') not in ('alumno', 'profesor') or payload.get('id') is None:
            raise exceptions.AuthenticationFailed('Sesión inválida o vencida.')
        return TokenUser(payload), payload

    def authenticate_header(self, request):
        return 'Bearer'


class _Base(BasePermission):
    message = NO_AUTORIZADO


class IsLoggedIn(_Base):
    def has_permission(self, request, view):
        return bool(request.user and getattr(request.user, 'is_authenticated', False))


class IsProfesor(IsLoggedIn):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.tipo == 'profesor'


class IsAlumno(IsLoggedIn):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.tipo == 'alumno'


class IsLoggedInReadProfesorWrite(IsLoggedIn):
    """Any logged-in user may read; only professors may write."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method in SAFE_METHODS or request.user.tipo == 'profesor'


def es_alumno_propio(user, alumno_id) -> bool:
    return user.tipo == 'alumno' and str(user.id) == str(alumno_id)


def exception_handler(exc, context):
    """Use {"error": ...} for auth failures, as the API contract states."""
    from rest_framework.views import exception_handler as drf_exception_handler  # lazy: avoids import cycle with settings
    response = drf_exception_handler(exc, context)
    if response is not None and response.status_code in (401, 403) and isinstance(response.data, dict):
        detail = response.data.get('detail')
        response.data = {'error': NO_AUTORIZADO if response.status_code == 403 else str(detail)}
    return response
