import { Component, OnInit, ChangeDetectionStrategy } from '@angular/core';
import { CrudAPIService } from 'src/app/servicios/crud-api.service';
import { AuthService } from 'src/app/servicios/auth.service';
import { MateriaCurso } from 'src/app/model/materias'; 
import { AsistenciaCurso } from 'src/app/model/materias';

@Component({
    selector: 'app-materia-alumn',
    templateUrl: './materia-alumn.page.html',
    styleUrls: ['./materia-alumn.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class MateriaAlumnPage implements OnInit {
  materias: any[] = [];
  alumnoId: number | undefined;
  totalClases: number = 20; // Cambia este valor según lo que necesites

  constructor(
    private crudAPIService: CrudAPIService,
    private authService: AuthService
  ) {}

  ngOnInit() {
    this.alumnoId = this.authService.getCurrentAlumnoId();
  }

  /** Ionic keeps this page alive, so the days are reloaded every time the student comes back to it. */
  ionViewWillEnter() {
    this.alumnoId = this.authService.getCurrentAlumnoId();
    this.loadMateriasConAsistencias();
  }

  loadMateriasConAsistencias() {
    this.crudAPIService.getMateriasConAsistencias().subscribe(
      (data: MateriaCurso[]) => {
        this.materias = data.map(materia => {
          const asistenciaDelAlumno = materia.asistencias.find(
            asistencia => asistencia.alumno === this.alumnoId
          );
  
          return {
            ...materia,
            asistenciaAlumno: asistenciaDelAlumno ? asistenciaDelAlumno.asistencia : 0
          };
        });
      },
      (error) => {
        console.error('Error al cargar materias:', error);
      }
    );
  }
  
  
  

  getAttendanceCount(asistencias: AsistenciaCurso[]): number {
    return asistencias.reduce((total, asistencia) => total + Number(asistencia.asistencia), 0);
  }

  getAttendancePercentage(diasAsistencia: number): number {
    return this.totalClases > 0 ? (diasAsistencia / this.totalClases) * 100 : 0;
  }
}

