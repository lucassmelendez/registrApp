# RegistrAPP

Class attendance with QR codes. A teacher opens a QR code for a course, students scan it
from their phone, and attendance is reviewed per student and per subject.

One codebase serves a responsive **web app** and a **mobile app** (Ionic + Angular, packaged
with Capacitor), backed by a **Django REST API**. All user-facing text is in Spanish.

## Contents

- [Quick start (Docker Compose)](#quick-start-docker-compose)
- [Demo users](#demo-users)
- [Environment variables](#environment-variables)
- [Admin: create courses and teachers](#admin-create-courses-and-teachers)
- [How it works](#how-it-works)
- [API](#api)
- [Local development](#local-development)
- [Mobile app](#mobile-app)
- [Tests](#tests)
- [Project structure](#project-structure)
- [Deploying](#deploying)
- [Known limitations](#known-limitations)

## Quick start (Docker Compose)

```bash
cp .env.example .env          # then edit .env and set DJANGO_SECRET_KEY
docker compose up -d --build
```

Open <http://localhost:4323>. Sign in with one of the [demo users](#demo-users).

Generate a secret key with `openssl rand -hex 32`.

Two containers run:

| Service | Role | Published |
| --- | --- | --- |
| `registrapp-web` | nginx serving the Angular build and proxying `/api`, `/admin` and `/static` | `4323:80` |
| `registrapp-api` | Django behind gunicorn, SQLite on the `registrapp-data` volume | none (private network) |

Only the web port is published. The API is reachable only through nginx, at `/api/`.

On the first start with an empty database the API runs the migrations and loads the
[demo data](#demo-users). Later starts leave your data alone. To start over, remove the
volume: `docker compose down -v`.

## Demo users

Loaded automatically into an empty database. **Every demo account uses the password
`demo1234`.** Do not keep them in a real deployment.

| Role | Name | Email | Courses |
| --- | --- | --- | --- |
| Teacher | Carolina Muñoz | `profesor@profesor.duoc.cl` | Programación Móvil, Ingeniería de Software |
| Teacher | Rodrigo Fuentes | `profesor2@profesor.duoc.cl` | Bases de Datos |
| Student | Camila Rojas | `camila.rojas@duocuc.cl` | |
| Student | Matías Soto | `matias.soto@duocuc.cl` | |
| Student | Valentina Pérez | `valentina.perez@duocuc.cl` | |
| Student | Sebastián Araya | `sebastian.araya@duocuc.cl` | |

The role comes from the account (teacher or student table), not from the email domain.
New students can register from the app; teachers are created in the [admin](#admin-create-courses-and-teachers).

The demo data also includes a few attendance records per student and course.

## Environment variables

Set them in `.env` (read by `docker-compose.yml`) or in your deployment platform.

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `DJANGO_SECRET_KEY` | yes | none | Signs sessions and API tokens. Use a long random value. |
| `DJANGO_ALLOWED_HOSTS` | for a domain | `registrapp-api,localhost` | Comma-separated hosts. Set your public domain to use the admin; `registrapp-api` (the internal name nginx uses) is always allowed. |
| `CSRF_TRUSTED_ORIGINS` | for a domain | empty | Origins allowed to submit the admin login, e.g. `https://app.example.com`. |
| `DJANGO_SUPERUSER_USERNAME` | no | empty | With the password below, creates an admin account on start. |
| `DJANGO_SUPERUSER_PASSWORD` | no | empty | Password for that account. Use a long one. |
| `DJANGO_SUPERUSER_EMAIL` | no | `admin@example.com` | Email of that account. |
| `CORS_ALLOWED_ORIGINS` | for the Android app | empty | Comma-separated origins allowed to call the API from another origin. The Android app uses `https://localhost`. |
| `DJANGO_TOKEN_MAX_AGE_DAYS` | no | `30` | How long a login lasts. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | no | empty | SMTP for the password-reset emails. |

Without `EMAIL_HOST`, password-reset codes are printed in the API logs
(`docker logs registrapp-api`) instead of being emailed.

Other settings (`DJANGO_DEBUG`, `SQLITE_PATH`, `EMAIL_BACKEND`) have safe defaults
and are already handled by the compose file.

## Admin: create courses and teachers

The app has no screens to create courses or teachers. Use the Django admin.

1. Set `DJANGO_SUPERUSER_USERNAME` and `DJANGO_SUPERUSER_PASSWORD` and (re)start the API.
2. Behind a domain, also set `DJANGO_ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` (see above).
3. Open `/admin/` and sign in.
4. Create a **Profesor** (passwords you type there are stored hashed), then a **Materia** whose
   `correo_profe` is that teacher's email. The teacher sees it under "Lista de Cursos".

The account is only created when it does not exist yet. To change its password later, use the admin.

## How it works

**Teacher**

1. Sign in, then **Generar QR** and pick a course.
2. The QR is shown for five minutes. Students scan it.
3. After the timer, or with **Ir a lista**, confirm who was present.
4. **Informes** shows attendance per course and downloads a PDF.

**Student**

1. Sign in, then **Ver QR** (scan).
2. Point the camera at the teacher's code. The app checks the student is within 100 m of the campus
   and shows a confirmation.
3. **Lista de Materias** shows the student's own attendance per course.

**Password reset.** "¿Olvidaste tu contraseña?" sends a six-digit code that expires after 15 minutes
and is blocked after five wrong tries.

**Session.** The login is stored in the browser and lasts 30 days, so closing the browser keeps you signed in.
After it expires, or if the API rejects the token, you are sent back to the login.

**Camera.** On the web the scanner uses the browser camera and needs **HTTPS** (or `localhost`).
In the mobile app it uses the native ML Kit scanner.

## API

Base path `/api/`. Every endpoint except the public ones needs `Authorization: Bearer <token>`,
returned by the login. A missing, invalid or expired token gives `401`; the wrong role gives `403`.

| Endpoint | Who |
| --- | --- |
| `POST /api/auth/registro/`, `/login/`, `/correo-existe/`, `/restablecer/solicitar/`, `/restablecer/confirmar/` | public |
| `GET /api/auth/yo/` | any signed-in user |
| `GET /api/materias/`, `GET /api/profesor/` | any signed-in user |
| `GET /api/asistencias/?alumno=<id>`, `GET /api/alumno-id/<email>/` | the student themself, or a teacher |
| `GET /api/asistencias_por_materia/` | teacher: all rows; student: only their own |
| everything else (students list, attendance writes, PDF, creating or deleting records) | teachers |

Passwords are stored hashed and are never returned by the API.

## Local development

Requirements: Node 20+ and Python 3.12.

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
npm start                             # http://localhost:4200, API at http://localhost:8000/api
```

The API address comes from `src/environments/environment.ts` (development) and
`environment.prod.ts` (`/api`, same origin, used by the Docker build).

## Mobile app

The native app is not served from the API's domain, so it talks to the server by its full
address, set in `src/environments/environment.android.ts`. Change it there if your domain differs.

1. On the server, allow the app's origin: set `CORS_ALLOWED_ORIGINS=https://localhost` and redeploy.
2. Build and install:

```bash
npm run build:android                 # builds the web code with the Android settings and syncs it
cd android && ./gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Requirements: JDK 17, the Android SDK (`ANDROID_HOME`) and, to install from the terminal, a phone
with USB debugging on. You can also copy the APK to the phone and open it.

The Android project is in `android/`. Signing keystores (`*.jks`) are not tracked by git (see `.gitignore`):
keep yours somewhere safe.

## Tests

```bash
cd RegistrAppDJ
SQLITE_PATH=$(mktemp -d)/t.sqlite3 DJANGO_DEBUG=true python manage.py test
```

The suite covers registration, login, password reset, password hashing, token expiry and
role permissions for every route.

## Project structure

```
RegistrAppDJ/             Django project
  API/                    models, views, auth, permissions, seed_demo command, tests
src/app/
  pages/                  one folder per screen
  servicios/              API services, auth service and HTTP interceptor
  guards/                 route guards by role
src/global.scss           design tokens and shared layout classes
docker/                   nginx config and the web image
docker-compose.yml        the two-container stack
PRODUCT.md                product context used for design work
```

## Deploying

Use `docker-compose.yml` on any Docker host (for example Dokploy):

1. Set `DJANGO_SECRET_KEY` and, to use the admin, the variables in [Environment variables](#environment-variables).
2. Give a domain **only to `registrapp-web`** (container port 80). Do not expose `registrapp-api`.
3. Change the published port in the compose file if `4323` is taken.
4. Serve it over HTTPS, otherwise the web camera will not work.

Data lives in the `registrapp-data` volume. Back it up if the data matters.

## Known limitations

- A student's scan is checked on the device but is **not sent to the server**. Attendance is
  recorded when the teacher confirms the list.
- There are no screens to create courses or teachers; use the [admin](#admin-create-courses-and-teachers).
- No rate limit on login attempts.
- The app is light-only (no dark mode).
