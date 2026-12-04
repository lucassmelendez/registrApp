import { Injectable } from '@angular/core';
import { Router } from '@angular/router';

@Injectable({
  providedIn: 'root',
})
export class AuthService {
  private user: { email: string; role: string; alumnoId?: number } | null = null;
  private token: string | null = null;

  constructor(private router: Router) {}

  // tipo e id vienen del servidor tras validar las credenciales
  login(email: string, tipo?: string, id?: number | string, token?: string) {
    this.token = token ?? null;
    const role = tipo ?? this.getUserRole(email);
    this.user = {
      email,
      role,
      alumnoId: role === 'alumno' && id !== undefined ? Number(id) : undefined,
    };
    // Otras operaciones de inicio de sesión
  }

  logout() {
    this.user = null;
    this.token = null;
    this.router.navigate(['/login']);
  }

  isAuthenticated(): boolean {
    return this.user !== null;
  }

  getUserRole(email: string): string {
    if (email.endsWith('@duocuc.cl')) {
      return 'alumno';
    } else if (email.endsWith('@profesor.duoc.cl')) {
      return 'profesor';
    }
    return 'invitado';
  }

  getToken(): string | null {
    return this.token;
  }

  getUser(): { email: string; role: string; alumnoId?: number } | null {
    return this.user;
  }

  // Cambiar la visibilidad a public
  public getAlumnoId(email: string): number | undefined {
    // El id real se guarda al iniciar sesión; aquí solo se consulta el usuario actual
    if (this.user && this.user.email === email) {
      return this.user.alumnoId;
    }
    return undefined;
  }

  // Método que retorna el alumnoId del usuario actual
  public getCurrentAlumnoId(): number | undefined {
    return this.user?.alumnoId;
  }
}
