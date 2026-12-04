import { Component, OnInit, ChangeDetectionStrategy } from '@angular/core';
import { ApiMateriasService } from 'src/app/servicios/api-materias.service'; // Importa el servicio
import { MateriaCurso } from 'src/app/model/materias'; // Importa la interfaz Materias
import { Router } from '@angular/router'; 

@Component({
    selector: 'app-cursos-qr',
    templateUrl: './cursos-qr.page.html',
    styleUrls: ['./cursos-qr.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class CursosQRPage implements OnInit {

  materia: MateriaCurso[] = []; // Almacena todas las materias
  correoProfesor: string | null = ''; // Correo del profesor logueado
  materiasDelProfesor: MateriaCurso[] = []; // Materias filtradas del profesor
  cargando = false;
  error = false;

  constructor(private apiMateriasService: ApiMateriasService,
              private router: Router
  ) {}

  ngOnInit() {
    this.cargarMaterias();
  }

  cargarMaterias() {
    // Recuperar el correo del profesor desde localStorage
    this.correoProfesor = localStorage.getItem('usuario');
    const correo = (this.correoProfesor ?? '').trim().toLowerCase();

    this.cargando = true;
    this.error = false;

    // Obtener las materias del API
    this.apiMateriasService.getMaterias().subscribe({
      next: (data) => {
        this.materia = data;

        // Filtrar las materias del profesor logueado (sin distinguir mayúsculas)
        this.materiasDelProfesor = this.materia.filter(
          (m) => (m.correo_profe ?? '').trim().toLowerCase() === correo
        );
        this.cargando = false;
      },
      error: (error) => {
        console.error('Error al obtener los datos:', error);
        this.materiasDelProfesor = [];
        this.error = true;
        this.cargando = false;
      },
    });
  }

  generarQrParaCurso(materia: MateriaCurso) {
    localStorage.setItem('cursoIdSeleccionado', String(materia.id));
    localStorage.setItem('nombreCurso', materia.nombre);
    this.router.navigate(['/qr-profe']); // Navega al componente QR
  }
}
