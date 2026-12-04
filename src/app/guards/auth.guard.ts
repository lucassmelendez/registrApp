import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../servicios/auth.service';

function homeDe(role: string): string {
  return role === 'profesor' ? '/home-profe' : '/home-alumno';
}

// Exige sesión; si se indica rol, exige ese rol (si no, redirige a su home).
export const sesionGuard = (rol?: 'profesor' | 'alumno'): CanActivateFn => () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  const user = auth.getUser();
  if (!user) {
    return router.createUrlTree(['/login']);
  }
  if (rol && user.role !== rol) {
    return router.createUrlTree([homeDe(user.role)]);
  }
  return true;
};

export const profesorGuard: CanActivateFn = sesionGuard('profesor');
export const alumnoGuard: CanActivateFn = sesionGuard('alumno');
export const autenticadoGuard: CanActivateFn = sesionGuard();

// Para '', intro y login: si ya hay sesión, entra directo a su home.
export const sinSesionGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  const user = auth.getUser();
  return user ? router.createUrlTree([homeDe(user.role)]) : true;
};
