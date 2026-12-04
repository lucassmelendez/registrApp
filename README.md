# RegistrAPP

Asistencia a clases con códigos QR. El profesor abre un QR para un curso, los alumnos lo escanean
desde el celular y la asistencia se revisa por alumno y por materia.

Un mismo código sirve una **app web** responsive y una **app móvil** (Ionic + Angular, empaquetada
con Capacitor), respaldadas por una **API REST en Django**. Todos los textos de la interfaz están en español.

## Contenido

- [Inicio rápido (Docker Compose)](#inicio-rápido-docker-compose)
- [Usuarios de demostración](#usuarios-de-demostración)
- [Variables de entorno](#variables-de-entorno)
- [Admin: crear cursos y profesores](#admin-crear-cursos-y-profesores)
- [Cómo funciona](#cómo-funciona)
- [API](#api)
- [Desarrollo local](#desarrollo-local)
- [App móvil](#app-móvil)
- [Pruebas](#pruebas)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Despliegue](#despliegue)
- [Limitaciones conocidas](#limitaciones-conocidas)

## Inicio rápido (Docker Compose)

```bash
cp .env.example .env          # luego edita .env y define DJANGO_SECRET_KEY
docker compose up -d --build
```

Abre <http://localhost:4323> e inicia sesión con uno de los [usuarios de demostración](#usuarios-de-demostración).

Genera una clave secreta con `openssl rand -hex 32`.

Se ejecutan dos contenedores:

| Servicio | Función | Publicado |
| --- | --- | --- |
| `registrapp-web` | nginx: sirve la build de Angular y redirige `/api`, `/admin` y `/static` | `4323:80` |
| `registrapp-api` | Django con gunicorn, SQLite en el volumen `registrapp-data` | no (red privada) |

Solo se publica el puerto web. La API es accesible únicamente a través de nginx, en `/api/`.

En el primer inicio con la base de datos vacía, la API ejecuta las migraciones y carga los
[datos de demostración](#usuarios-de-demostración). Los inicios siguientes no tocan tus datos.
Para empezar de cero, elimina el volumen: `docker compose down -v`.

## Usuarios de demostración

Se cargan automáticamente en una base de datos vacía. **Todas las cuentas de demostración usan la
contraseña `demo1234`.** No las dejes en un despliegue real.

| Rol | Nombre | Correo | Cursos |
| --- | --- | --- | --- |
| Profesor | Carolina Muñoz | `profesor@profesor.duoc.cl` | Programación Móvil, Ingeniería de Software |
| Profesor | Rodrigo Fuentes | `profesor2@profesor.duoc.cl` | Bases de Datos |
| Alumno | Camila Rojas | `camila.rojas@duocuc.cl` | |
| Alumno | Matías Soto | `matias.soto@duocuc.cl` | |
| Alumno | Valentina Pérez | `valentina.perez@duocuc.cl` | |
| Alumno | Sebastián Araya | `sebastian.araya@duocuc.cl` | |

El rol depende de la cuenta (tabla de profesores o de alumnos), no del dominio del correo.
Los alumnos nuevos pueden registrarse desde la app; los profesores se crean en el [admin](#admin-crear-cursos-y-profesores).

Los datos de demostración incluyen además algunos registros de asistencia por alumno y curso.

## Variables de entorno

Defínelas en `.env` (lo lee `docker-compose.yml`) o en tu plataforma de despliegue.

| Variable | Obligatoria | Valor por defecto | Para qué sirve |
| --- | --- | --- | --- |
| `DJANGO_SECRET_KEY` | sí | ninguno | Firma las sesiones y los tokens de la API. Usa un valor largo y aleatorio. |
| `DJANGO_ALLOWED_HOSTS` | con dominio | `registrapp-api,localhost` | Hosts separados por coma. Define tu dominio público para usar el admin; `registrapp-api` (el nombre interno que usa nginx) siempre está permitido. |
| `CSRF_TRUSTED_ORIGINS` | con dominio | vacío | Orígenes autorizados para el login del admin, por ejemplo `https://app.ejemplo.com`. |
| `DJANGO_SUPERUSER_USERNAME` | no | vacío | Junto con la contraseña, crea una cuenta de administrador al iniciar. |
| `DJANGO_SUPERUSER_PASSWORD` | no | vacío | Contraseña de esa cuenta. Usa una larga. |
| `DJANGO_SUPERUSER_EMAIL` | no | `admin@example.com` | Correo de esa cuenta. |
| `CORS_ALLOWED_ORIGINS` | para la app Android | vacío | Orígenes, separados por coma, que pueden llamar a la API desde otro origen. La app Android usa `https://localhost`. |
| `DJANGO_TOKEN_MAX_AGE_DAYS` | no | `30` | Cuánto dura una sesión iniciada. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | no | vacío | SMTP para los correos de restablecimiento de contraseña. |

Sin `EMAIL_HOST`, los códigos de restablecimiento se imprimen en los logs de la API
(`docker logs registrapp-api`) en lugar de enviarse por correo.

Otras opciones (`DJANGO_DEBUG`, `SQLITE_PATH`, `EMAIL_BACKEND`) tienen valores seguros por defecto
y ya las gestiona el archivo compose.

## Admin: crear cursos y profesores

La app no tiene pantallas para crear cursos ni profesores. Usa el admin de Django.

1. Define `DJANGO_SUPERUSER_USERNAME` y `DJANGO_SUPERUSER_PASSWORD` y (re)inicia la API.
2. Detrás de un dominio, define también `DJANGO_ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` (ver arriba).
3. Abre `/admin/` e inicia sesión.
4. Crea un **Profesor** (las contraseñas que escribas ahí se guardan cifradas) y luego una **Materia**
   cuyo `correo_profe` sea el correo de ese profesor. El profesor la verá en "Lista de Cursos".

La cuenta solo se crea si todavía no existe. Para cambiar su contraseña después, usa el admin.

## Cómo funciona

**Profesor**

1. Inicia sesión, entra a **Generar QR** y elige un curso.
2. El QR se muestra durante cinco minutos. Los alumnos lo escanean.
3. Con **Ir a lista** (o al terminar el temporizador) ves a los alumnos: los que ya escanearon aparecen
   marcados solos, y puedes marcar a mano a quien falte. Confirma al terminar.
4. **Informes** muestra la asistencia por curso y descarga un PDF.

**Alumno**

1. Inicia sesión y entra a **Ver QR** (escanear).
2. Apunta la cámara al código del profesor. La app comprueba que el alumno esté a menos de 100 m del
   campus y, si es así, registra su asistencia en el servidor y muestra una confirmación.
3. **Lista de Materias** muestra la asistencia del propio alumno por curso.

**Restablecer contraseña.** "¿Olvidaste tu contraseña?" envía un código de seis dígitos que vence a los
15 minutos y se bloquea tras cinco intentos fallidos.

**Sesión.** El inicio de sesión se guarda en el navegador y dura 30 días, así que cerrar el navegador
no cierra tu sesión. Si vence, o si la API rechaza el token, vuelves al login.

**Cámara.** En la web el escáner usa la cámara del navegador y requiere **HTTPS** (o `localhost`).
En la app móvil usa el escáner nativo de ML Kit.

## API

Ruta base `/api/`. Todos los endpoints, salvo los públicos, requieren `Authorization: Bearer <token>`,
que entrega el login. Un token ausente, inválido o vencido responde `401`; un rol incorrecto responde `403`.

| Endpoint | Quién |
| --- | --- |
| `POST /api/auth/registro/`, `/login/`, `/correo-existe/`, `/restablecer/solicitar/`, `/restablecer/confirmar/` | público |
| `GET /api/auth/yo/` | cualquier usuario con sesión |
| `GET /api/materias/`, `GET /api/profesor/` | cualquier usuario con sesión |
| `POST /api/asistencias/marcar/` (envía el código del QR) | alumnos |
| `POST /api/qr/` (código firmado de uno de sus cursos), `GET /api/asistencias/presentes/?materia=<id>` | el profesor dueño del curso |
| `GET /api/asistencias/?alumno=<id>`, `GET /api/alumno-id/<correo>/` | el propio alumno, o un profesor |
| `GET /api/asistencias_por_materia/` | profesor: todas las filas; alumno: solo las suyas |
| todo lo demás (lista de alumnos, escritura de asistencias, PDF, crear o borrar registros) | profesores |

Las contraseñas se guardan cifradas y la API nunca las devuelve.

## Desarrollo local

Requisitos: Node 20+ y Python 3.12.

**Backend**

```bash
cd RegistrAppDJ
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=true
python manage.py migrate
python manage.py seed_demo --if-empty
python manage.py runserver            # http://localhost:8000
```

**Frontend**

```bash
npm install
npm start                             # http://localhost:4200, API en http://localhost:8000/api
```

La dirección de la API sale de `src/environments/environment.ts` (desarrollo) y de
`environment.prod.ts` (`/api`, mismo origen, usado por la build de Docker).

## App móvil

La app nativa no se sirve desde el dominio de la API, así que se conecta al servidor por su dirección
completa, definida en `src/environments/environment.android.ts`. Cámbiala ahí si tu dominio es distinto.

1. En el servidor, permite el origen de la app: define `CORS_ALLOWED_ORIGINS=https://localhost` y vuelve a desplegar.
2. Compila e instala:

```bash
npm run build:android                 # compila el código web con la configuración Android y lo sincroniza
cd android && ./gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Requisitos: JDK 21, el SDK de Android (`ANDROID_HOME`) y, para instalar desde la terminal, un celular
con la depuración USB activa. También puedes copiar el APK al celular y abrirlo.

**Lugar permitido para registrar asistencia.** Por defecto es el campus de Duoc UC, a 100 m a la redonda.
Para probar desde otro lugar, defínelo al compilar (no se guarda en git):

```bash
CAMPUS_LAT=-33.5 CAMPUS_LNG=-70.5 CAMPUS_RADIO_M=200 npm run build:android
```

`CAMPUS_LAT` y `CAMPUS_LNG` van en grados y `CAMPUS_RADIO_M` en metros. Cada una es opcional.
Solo aplica a la build de Android; la web usa los valores por defecto de `src/environments/campus.ts`.

El proyecto Android está en `android/`. Las llaves de firma (`*.jks`) no se versionan en git (ver `.gitignore`):
guarda la tuya en un lugar seguro.

## Pruebas

```bash
cd RegistrAppDJ
SQLITE_PATH=$(mktemp -d)/t.sqlite3 DJANGO_DEBUG=true python manage.py test
```

La suite cubre registro, login, restablecimiento de contraseña, cifrado de contraseñas, vencimiento
de tokens y permisos por rol en cada ruta.

## Estructura del proyecto

```
RegistrAppDJ/             Proyecto Django
  API/                    modelos, vistas, autenticación, permisos, comando seed_demo, pruebas
src/app/
  pages/                  una carpeta por pantalla
  servicios/              servicios de la API, servicio de autenticación e interceptor HTTP
  guards/                 guards de rutas por rol
src/global.scss           tokens de diseño y clases de layout compartidas
docker/                   configuración de nginx e imagen web
docker-compose.yml        el stack de dos contenedores
PRODUCT.md                contexto de producto usado en el trabajo de diseño
```

## Despliegue

Usa `docker-compose.yml` en cualquier host con Docker (por ejemplo Dokploy):

1. Define `DJANGO_SECRET_KEY` y, para usar el admin, las variables de [Variables de entorno](#variables-de-entorno).
2. Asigna un dominio **solo a `registrapp-web`** (puerto 80 del contenedor). No expongas `registrapp-api`.
3. Cambia el puerto publicado en el archivo compose si `4323` está ocupado.
4. Sírvelo por HTTPS; de lo contrario la cámara web no funcionará.

Los datos viven en el volumen `registrapp-data`. Respáldalo si los datos importan.

## Limitaciones conocidas

- El QR lleva un código firmado por el servidor que vale 5 minutos (más 30 s de margen). Quien tenga una
  foto del QR puede escanearlo desde otro lugar mientras siga vigente; la validación de ubicación ocurre
  en el celular del alumno y no se comprueba en el servidor.
- La fecha de la asistencia es la del servidor (UTC), así que una clase nocturna puede quedar en el día siguiente.
- No hay pantallas para crear cursos ni profesores; usa el [admin](#admin-crear-cursos-y-profesores).
- No hay límite de intentos de inicio de sesión.
- La app solo tiene tema claro (sin modo oscuro).
