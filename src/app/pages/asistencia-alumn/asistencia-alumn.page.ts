// asistencia-alumn.page.ts
import { Component, OnDestroy, OnInit, ChangeDetectionStrategy } from '@angular/core';
import { AlertController, NavController } from '@ionic/angular';
import { ClaseService } from 'src/app/servicios/clase.service';
import { CrudAPIService } from 'src/app/servicios/crud-api.service';
import { AlumnoConPresente } from 'src/app/model/alumno';
import { ApiMateriasService } from 'src/app/servicios/api-materias.service';

const SEGUNDOS_ENTRE_CONSULTAS = 4;

@Component({
    selector: 'app-asistencia-alumn',
    templateUrl: './asistencia-alumn.page.html',
    styleUrls: ['./asistencia-alumn.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class AsistenciaAlumnPage implements OnInit, OnDestroy {
  students: AlumnoConPresente[] = [];
  private materiaId = 0;
  private sondeo: ReturnType<typeof setInterval> | null = null;

  constructor(
    private alertController: AlertController,
    private claseService: ClaseService,
    private crudAPIService: CrudAPIService,
    private navCtrl: NavController,
    private apiMateriasService: ApiMateriasService
  ) {}

  ngOnInit() {
    this.materiaId = Number(localStorage.getItem('cursoIdSeleccionado'));
    this.loadAlumnos();
    this.iniciarSondeo();
  }

  ngOnDestroy() {
    this.detenerSondeo();
  }

  ionViewWillLeave() {
    this.detenerSondeo();
  }

  loadAlumnos() {
    this.crudAPIService.getAlumno().subscribe(
      (data) => {
        this.students = data.map((student) => ({
          ...student,
          presente: false,
        })) as AlumnoConPresente[];
        this.cargarPresentes();
      },
      (error) => {
        console.error('Error al obtener los datos de los alumnos:', error);
      }
    );
  }

  /** Students who scanned the QR are recorded by the server; here they get checked automatically. */
  private iniciarSondeo() {
    this.detenerSondeo();
    this.sondeo = setInterval(() => this.cargarPresentes(), SEGUNDOS_ENTRE_CONSULTAS * 1000);
  }

  private detenerSondeo() {
    if (this.sondeo) {
      clearInterval(this.sondeo);
      this.sondeo = null;
    }
  }

  private cargarPresentes() {
    if (!this.materiaId) {
      return;
    }
    this.apiMateriasService.getPresentes(this.materiaId).subscribe({
      next: ({ alumnos }) => {
        const presentes = new Set(alumnos);
        for (const student of this.students) {
          if (presentes.has(Number(student.id))) {
            student.presente = true;
          }
        }
      },
      error: (error) => console.error('Error al consultar quién ya escaneó:', error),
    });
  }

  toggleAttendance(student: AlumnoConPresente, event: any) {
    student.presente = event.detail.checked;
  }

  async confirmarAsistencia() {
    this.detenerSondeo();

    for (const student of this.students) {
      if (student.presente) {
        const asistenciaData = {
          alumno: student.id ? parseInt(student.id, 10) : 0,
          materia: this.materiaId,
          fecha: new Date().toISOString(),
          presente: true,
        };

        try {
          await this.apiMateriasService.actualizarAsistencia(asistenciaData).toPromise();
          this.claseService.incrementarClases();

          const alert = await this.alertController.create({
            message: 'Asistencia registrada exitosamente',
            buttons: ['OK'],
          });
          await alert.present();
        } catch (error) {
          console.error('Error al registrar la asistencia:', error);
        }
      }
    }

    this.navCtrl.navigateForward(['/home-profe']);
  }
}
