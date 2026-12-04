import { environment } from 'src/environments/environment';
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, retry } from 'rxjs';
import { MateriaCurso } from '../model/materias';
import { AsistenciaCurso } from 'src/app/model/materias';


@Injectable({
  providedIn: 'root'
})
export class ApiMateriasService {
  private apiUrl = `${environment.apiUrl}/materias/`; // Solo usa una URL base
  private api = environment.apiUrl;

  constructor(private http: HttpClient) { }

  getMaterias(): Observable<any> {
    return this.http.get<any>(this.apiUrl); // Usa la misma URL para obtener materias
  }

  getTotalClases(materiaId: number): Observable<MateriaCurso> {
    return this.http.get<MateriaCurso>(`${this.apiUrl}${materiaId}/`); // Usa apiUrl aquí también
  }

  actualizarAsistencia(asistenciaData: any): Observable<any> {
    return this.http.post(`${this.api}/asistencias/`, asistenciaData);
  }

  /** Teacher: asks the server for a signed QR code for one of their courses. */
  emitirQr(materiaId: number): Observable<{ token: string; expira_en: number; materia: string }> {
    return this.http.post<{ token: string; expira_en: number; materia: string }>(`${this.api}/qr/`, { materia: materiaId });
  }

  /** Student: sends a scanned QR code to be recorded as present. */
  marcarAsistencia(token: string): Observable<{ materia: string; ya_registrada: boolean }> {
    return this.http.post<{ materia: string; ya_registrada: boolean }>(`${this.api}/asistencias/marcar/`, { token });
  }

  /** Teacher: ids of the students already recorded as present today in a course. */
  getPresentes(materiaId: number): Observable<{ alumnos: number[] }> {
    return this.http.get<{ alumnos: number[] }>(`${this.api}/asistencias/presentes/`, { params: { materia: materiaId } });
  }

  
}
