from django.contrib import admin

from .auth_views import hash_password, is_hashed
from .models import *


class HashedPasswordAdmin(admin.ModelAdmin):
    """Stores passwords entered in the admin as hashes, like the API does."""

    def save_model(self, request, obj, form, change):
        for campo in ('password', 'password2'):
            valor = getattr(obj, campo, '')
            if valor and not is_hashed(valor):
                setattr(obj, campo, hash_password(valor))
        super().save_model(request, obj, form, change)


admin.site.register(Usuario)
admin.site.register(alumno, HashedPasswordAdmin)
admin.site.register(profesor, HashedPasswordAdmin)
admin.site.register(materias)
admin.site.register(Asistencia)
