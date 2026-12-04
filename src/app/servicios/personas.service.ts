import { Injectable } from '@angular/core';
import { Persona } from '../model/Persona';
import { Alumno } from '../model/alumno';
import { Observable } from 'rxjs';
import { Profesor } from '../model/profesor';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { AuthService } from './auth.service';
import { environment } from 'src/environments/environment';

export interface LoginRespuesta {
  tipo: 'alumno' | 'profesor';
  usuario: Alumno | Profesor;
  token?: string;
}

@Injectable({
  providedIn: 'root'
})
export class PersonasService {

  private api = environment.apiUrl;

  constructor(private http: HttpClient, private auth: AuthService) {}

  grabar(persona: Persona): Promise<any> {
    const datos = { ...persona, edad: persona.edad ?? 0 };
    return this.http.post(`${this.api}/usuario/`, datos).toPromise();
  }

  async registrarAlumno(alumno: Alumno): Promise<void> {
    try {
      await this.http.post(`${this.api}/auth/registro/`, alumno).toPromise();
    } catch (error) {
      console.error("Error al registrar el alumno:", error);
      throw error;
    }
  }

  listarTodo(): Observable<Alumno[]> {
    return this.http.get<Alumno[]>(`${this.api}/alumno/`);
  }

  eliminar(id: any): Promise<any> {
    return this.http.delete(`${this.api}/alumno/${id}/`).toPromise();
  }

  async loginCompleto(email: string, password: string): Promise<LoginRespuesta | null> {
    try {
      const respuesta = await this.http
        .post<LoginRespuesta>(`${this.api}/auth/login/`, { correo: email, password })
        .toPromise();
      return respuesta ?? null;
    } catch (error) {
      if (error instanceof HttpErrorResponse && error.status === 401) {
        return null;
      }
      console.error("Error en la autenticación:", error);
      throw error;
    }
  }

  async login(email: string, password: string): Promise<Alumno | Profesor | null> {
    const respuesta = await this.loginCompleto(email, password);
    return respuesta ? respuesta.usuario : null;
  }

  async verificar_correo(email: string): Promise<boolean> {
    try {
      const respuesta = await this.http
        .post<{ existe: boolean }>(`${this.api}/auth/correo-existe/`, { correo: email })
        .toPromise();
      return !!respuesta?.existe;
    } catch (error) {
      console.error("Error en la verificación de correo:", error);
      return false;
    }
  }

  async enviarCorreoRestablecimiento(email: string): Promise<void> {
    try {
      await this.http.post(`${this.api}/auth/restablecer/solicitar/`, { correo: email }).toPromise();
    } catch (error) {
      console.error("Error al enviar el correo de restablecimiento:", error);
      throw error;
    }
  }

  async confirmarRestablecimiento(email: string, codigo: string, password: string): Promise<void> {
    await this.http
      .post(`${this.api}/auth/restablecer/confirmar/`, { correo: email, codigo, password })
      .toPromise();
  }

  async getUsuarioActual(_email?: string): Promise<Alumno | Profesor | null> {
    try {
      const respuesta = await this.http
        .get<{ tipo: string; usuario: Alumno | Profesor }>(`${this.api}/auth/yo/`)
        .toPromise();
      return respuesta?.usuario ?? null;
    } catch (error) {
      console.error("Error al obtener el usuario actual:", error);
      return null;
    }
  }
}
