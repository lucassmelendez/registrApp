import { MateriaCurso } from 'src/app/model/materias';
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from 'src/environments/environment';
import { Alumno } from '../model/alumno'; // Importar las interfaces necesarias
import { AsistenciaCurso } from 'src/app/model/materias';


@Injectable({
  providedIn: 'root'
})
export class CrudAPIService {
  private rutaApiAlumno = `${environment.apiUrl}/alumno/`;
  private rutaIncrementarAsistencia = `${environment.apiUrl}/incrementar_asistencia/`;
  private rutaAsistenciasPorMateria = `${environment.apiUrl}/asistencias_por_materia/`;
  private apiUrl = environment.apiUrl;

  constructor(private http: HttpClient) {}

  // Métodos de interacción con la API
  getAlumno(): Observable<Alumno[]> {
    return this.http.get<Alumno[]>(this.rutaApiAlumno);
  }

  incrementarAsistencia(data: { correo: string }): Observable<any> {
    return this.http.post(this.rutaIncrementarAsistencia, data);
  }

  getAlumnoPDF(): Observable<Blob> {
    return this.http.get(`${this.rutaApiAlumno}pdf/`, { responseType: 'blob' });
  }

  getMateriasConAsistencias(): Observable<MateriaCurso[]> {
    return this.http.get<MateriaCurso[]>(this.rutaAsistenciasPorMateria);
  }
}
