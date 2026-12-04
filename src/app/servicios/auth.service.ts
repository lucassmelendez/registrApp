import { Injectable } from '@angular/core';
import { Router } from '@angular/router';

export type TipoUsuario = 'alumno' | 'profesor';

export interface SesionUsuario {
  id: number;
  correo: string;
  nombre?: string;
  apellido?: string;
}

export interface Sesion {
  token: string;
  tipo: TipoUsuario;
  usuario: SesionUsuario;
}

// Respuesta de POST /api/auth/login/
export interface RespuestaLogin {
  tipo: string;
  usuario: any;
  token?: string;
}

const SESSION_KEY = 'ra_session';
const LEGACY_KEYS_TO_CLEAR = [
  'usuario',
  'tipoUsuario',
  'cursoIdSeleccionado',
  'nombreCurso',
  'codigoQR',
];

@Injectable({
  providedIn: 'root',
})
export class AuthService {
  private session: Sesion | null = null;

  constructor(private router: Router) {
    this.session = this.restore();
    if (this.session) {
      this.writeLegacyKeys(this.session);
    }
  }

  // Recibe la respuesta completa del servidor tras validar las credenciales
  login(respuesta: RespuestaLogin) {
    const tipo = respuesta.tipo as TipoUsuario;
    const u = respuesta.usuario ?? {};
    if ((tipo !== 'alumno' && tipo !== 'profesor') || !respuesta.token || !u.correo) {
      this.clearSession();
      return;
    }
    this.session = {
      token: respuesta.token,
      tipo,
      usuario: {
        id: Number(u.id),
        correo: String(u.correo),
        nombre: u.nombre,
        apellido: u.apellido,
      },
    };
    this.persist();
    this.writeLegacyKeys(this.session);
  }

  // Limpia la sesión sin navegar
  clearSession() {
    this.session = null;
    try {
      localStorage.removeItem(SESSION_KEY);
      LEGACY_KEYS_TO_CLEAR.forEach((k) => localStorage.removeItem(k));
    } catch {
      // almacenamiento no disponible
    }
  }

  logout() {
    this.clearSession();
    this.router.navigate(['/login']);
  }

  isAuthenticated(): boolean {
    return this.session !== null;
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
    return this.session?.token ?? null;
  }

  getUser(): { email: string; role: string; alumnoId?: number } | null {
    if (!this.session) {
      return null;
    }
    return {
      email: this.session.usuario.correo,
      role: this.session.tipo,
      alumnoId: this.session.tipo === 'alumno' ? this.session.usuario.id : undefined,
    };
  }

  public getAlumnoId(email: string): number | undefined {
    const user = this.getUser();
    if (user && user.email.toLowerCase() === email.toLowerCase()) {
      return user.alumnoId;
    }
    return undefined;
  }

  public getCurrentAlumnoId(): number | undefined {
    return this.getUser()?.alumnoId;
  }

  private persist() {
    try {
      localStorage.setItem(SESSION_KEY, JSON.stringify(this.session));
    } catch {
      // almacenamiento no disponible: la sesión queda solo en memoria
    }
  }

  private writeLegacyKeys(s: Sesion) {
    try {
      localStorage.setItem('usuario', s.usuario.correo);
      localStorage.setItem('tipoUsuario', s.tipo);
    } catch {
      // almacenamiento no disponible
    }
  }

  private restore(): Sesion | null {
    try {
      const raw = localStorage.getItem(SESSION_KEY);
      if (!raw) {
        return null;
      }
      const s = JSON.parse(raw);
      if (
        s &&
        typeof s.token === 'string' && s.token &&
        (s.tipo === 'alumno' || s.tipo === 'profesor') &&
        s.usuario && typeof s.usuario.correo === 'string'
      ) {
        return s as Sesion;
      }
      localStorage.removeItem(SESSION_KEY);
    } catch {
      try {
        localStorage.removeItem(SESSION_KEY);
      } catch {
        // ignorar
      }
    }
    return null;
  }
}
