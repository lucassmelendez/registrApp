from .models import *
from rest_framework import serializers
from django.contrib.auth.hashers import make_password
from .auth_views import normalizar_correo

class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = '__all__'

class AsistenciaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Asistencia
        fields = ['alumno', 'nombre', 'fecha', 'presente']

class MateriasSerializer(serializers.ModelSerializer):
    asistencias = AsistenciaSerializer(many=True, read_only=True)

    class Meta:
        model = materias 
        fields = ['id', 'nombre', 'asistencias', 'correo_profe', 'totalClases']

class _HashPasswordMixin:
    """Hashes password on create and never stores password2."""

    def create(self, validated_data):
        validated_data['password'] = make_password(validated_data['password'])
        validated_data['password2'] = ''
        if 'correo' in validated_data:
            validated_data['correo'] = normalizar_correo(validated_data['correo'])
        return super().create(validated_data)


class AlumnoSerializer(_HashPasswordMixin, serializers.ModelSerializer):
    asistencias = AsistenciaSerializer(many=True, read_only=True)

    class Meta:
        model = alumno
        fields = '__all__'
        extra_kwargs = {
            'password': {'write_only': True},
            'password2': {'write_only': True, 'required': False},
        }

class ProfesorSerializer(_HashPasswordMixin, serializers.ModelSerializer):
    class Meta:
        model = profesor
        fields = '__all__'
        extra_kwargs = {
            'password': {'write_only': True},
            'password2': {'write_only': True, 'required': False},
        }
