// qr-profe.page.ts
import { Component, OnInit, OnDestroy, ChangeDetectionStrategy } from '@angular/core';
import { NavController } from '@ionic/angular';
import { ApiMateriasService } from 'src/app/servicios/api-materias.service';

@Component({
    selector: 'app-qr-profe',
    templateUrl: './qr-profe.page.html',
    styleUrls: ['./qr-profe.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class QrProfePage implements OnInit, OnDestroy {
  valorQR: string = '';
  tiempoRestante: number = 300; // 5 minutos en segundos
  intervalId: any;
  mensajeEstado: string = '';

  constructor(private navCtrl: NavController, private apiMateriasService: ApiMateriasService) {}

  ngOnInit() {
    if (!localStorage.getItem('cursoIdSeleccionado')) {
      this.navCtrl.navigateRoot('/cursos-qr');
      return;
    }
    this.actualizarQr();
    this.iniciarTemporizador();
  }

  ngOnDestroy() {
    this.limpiarTemporizador();
  }

  ionViewWillLeave() {
    this.limpiarTemporizador();
  }

  private limpiarTemporizador() {
    if (this.intervalId) {
      clearInterval(this.intervalId);
      this.intervalId = null;
    }
  }

  iniciarTemporizador() {
    this.intervalId = setInterval(() => {
      this.tiempoRestante--;

      if (this.tiempoRestante <= 0) {
        clearInterval(this.intervalId);
        this.redirigir();
      }
    }, 1000);
  }

  redirigir() {
    this.navCtrl.navigateForward('/asistencia-alumn');
  }

  /** The QR holds a code signed by the server, so students cannot forge it. */
  actualizarQr() {
    const materiaId = Number(localStorage.getItem('cursoIdSeleccionado'));
    this.apiMateriasService.emitirQr(materiaId).subscribe({
      next: (respuesta) => {
        this.valorQR = respuesta.token;
        this.mensajeEstado = 'QR generado correctamente.';
      },
      error: (error) => {
        console.error('No se pudo generar el QR:', error);
        this.valorQR = '';
        this.mensajeEstado = 'No se pudo generar el QR. Vuelve a elegir el curso e inténtalo de nuevo.';
      },
    });
  }
}
