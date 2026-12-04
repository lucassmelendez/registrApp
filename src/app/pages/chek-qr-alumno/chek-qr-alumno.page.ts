// chek-qr-alumno.page.ts
import { Component, ElementRef, OnDestroy, OnInit, ViewChild, ChangeDetectionStrategy } from '@angular/core';
import { Capacitor } from '@capacitor/core';
import jsQR from 'jsqr';
import { AlertController , NavController} from '@ionic/angular';
import { Geolocation } from '@capacitor/geolocation';
import { campus } from 'src/environments/campus';
import { ApiMateriasService } from 'src/app/servicios/api-materias.service';
import { HttpErrorResponse } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';


@Component({
    selector: 'app-chek-qr-alumno',
    templateUrl: './chek-qr-alumno.page.html',
    styleUrls: ['./chek-qr-alumno.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class ChekQRAlumnoPage implements OnInit, OnDestroy {
  @ViewChild('video', { static: true }) videoRef!: ElementRef<HTMLVideoElement>;

  isSupported = false;
  escaneandoWeb = false;
  errorWeb = '';
  private stream: MediaStream | null = null;
  private frameId: number | null = null;
  private canvas: HTMLCanvasElement | null = null;
  private sesionWeb = 0;
  camaraLista = false;
  userLat: number;
  userLng: number;
  readonly duocLat: number = campus.lat;
  readonly duocLng: number = campus.lng;
  readonly maxDistance: number = campus.radioM;

  constructor(
    private alertController: AlertController,
    private apiMateriasService: ApiMateriasService,
    private navCtrl: NavController,
  ) {}

  ngOnInit() {
    // Web y app usan el mismo escáner (cámara del WebView + jsQR), sin componentes extra de Google.
    // Si no es contexto seguro se deja el botón activo para explicar el motivo.
    this.isSupported = !!navigator.mediaDevices?.getUserMedia || !window.isSecureContext;
  }

  ngOnDestroy() {
    this.detenerCamaraWeb();
  }

  ionViewWillLeave() {
    this.detenerCamaraWeb();
  }

  async scan(): Promise<void> {
    // En el celular la ubicación se pide antes para avisar de inmediato si el GPS está apagado.
    // En la web el navegador la pide por sí mismo al terminar de escanear.
    if (Capacitor.isNativePlatform() && !(await this.requestLocationPermission())) {
      return;
    }
    await this.iniciarEscaneoWeb();
  }

  /** Checks the student is on campus, then records the attendance on the server. */
  private async procesarEscaneo(token: string): Promise<void> {
    const ubicacionOk = await this.obtenerUbicacion();
    if (!ubicacionOk) {
      return;
    }
    if (!this.isDentroDelRango()) {
      this.presentAlert('Fuera de Rango', 'Estás fuera del rango del edificio de DuocUC.');
      return;
    }
    try {
      const respuesta = await firstValueFrom(this.apiMateriasService.marcarAsistencia(token));
      this.presentAlert('Asistencia registrada', `Quedaste presente en ${respuesta.materia}.`);
      this.navCtrl.navigateForward(['/check-alumn']);
    } catch (error) {
      console.error('Error al registrar la asistencia:', error);
      const detalle = error instanceof HttpErrorResponse ? error.error?.error : undefined;
      this.presentAlert('No se pudo registrar', detalle ?? 'No se pudo registrar la asistencia. Inténtalo de nuevo.');
    }
  }

  async requestLocationPermission(): Promise<boolean> {
    try {
      const permission = await Geolocation.requestPermissions();
      if (permission.location !== 'granted') {
        this.presentAlert('Permiso Denegado', 'Permite el acceso a la ubicación en los ajustes del celular.');
        return false;
      }
      return true;
    } catch (error) {
      console.error('Error al solicitar permisos de ubicación:', error);
      const apagado = String((error as { message?: string } | null)?.message ?? '').includes('not enabled');
      this.presentAlert(
        apagado ? 'Ubicación apagada' : 'Error',
        apagado
          ? 'Activa la ubicación (GPS) del celular y vuelve a pulsar Escanear.'
          : 'No se pudo solicitar el permiso de ubicación.'
      );
      return false;
    }
  }

  async obtenerUbicacion(): Promise<boolean> {
    try {
      const position = await Geolocation.getCurrentPosition();
      this.userLat = position.coords.latitude;
      this.userLng = position.coords.longitude;
      return true;
    } catch (error) {
      console.error('Error al obtener ubicación:', error);
      this.presentAlert(
        'Error',
        Capacitor.isNativePlatform()
          ? 'No se pudo obtener la ubicación.'
          : 'No se pudo obtener la ubicación. Activa el permiso de ubicación del navegador.'
      );
      return false;
    }
  }

  // ---- Escáner web (cámara del navegador + jsQR) ----

  async iniciarEscaneoWeb(): Promise<void> {
    if (this.escaneandoWeb) {
      return;
    }
    this.errorWeb = '';

    if (!window.isSecureContext) {
      this.errorWeb = 'La cámara solo funciona en conexiones seguras (HTTPS).';
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      this.errorWeb = 'No se encontró una cámara disponible en este dispositivo.';
      return;
    }

    const sesion = ++this.sesionWeb;
    this.escaneandoWeb = true;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment' },
      });
      if (sesion !== this.sesionWeb) {
        // Se canceló mientras se esperaba el permiso.
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      this.stream = stream;
      const video = this.videoRef.nativeElement;
      video.setAttribute('playsinline', 'true');
      video.muted = true;
      video.srcObject = stream;
      await video.play();
      this.camaraLista = true;
      this.frameId = requestAnimationFrame(() => this.leerFrame(sesion));
    } catch (error) {
      if (sesion !== this.sesionWeb) {
        return;
      }
      console.error('Error al abrir la cámara:', error);
      this.detenerCamaraWeb();
      this.errorWeb = this.mensajeErrorCamara(error);
    }
  }

  cancelarEscaneoWeb(): void {
    this.detenerCamaraWeb();
  }

  private mensajeErrorCamara(error: unknown): string {
    const nombre = (error as { name?: string } | null)?.name ?? '';
    if (nombre === 'NotAllowedError' || nombre === 'PermissionDeniedError' || nombre === 'SecurityError') {
      return 'Permiso de cámara denegado. Actívalo en los ajustes del navegador o del celular.';
    }
    if (nombre === 'NotFoundError' || nombre === 'DevicesNotFoundError' || nombre === 'OverconstrainedError') {
      return 'No se encontró una cámara disponible en este dispositivo.';
    }
    return 'No se pudo abrir la cámara.';
  }

  private leerFrame(sesion: number): void {
    if (sesion !== this.sesionWeb || !this.escaneandoWeb) {
      return;
    }
    const video = this.videoRef.nativeElement;
    if (video.readyState === video.HAVE_ENOUGH_DATA && video.videoWidth > 0) {
      const canvas = this.canvas ?? (this.canvas = document.createElement('canvas'));
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d', { willReadFrequently: true });
      if (ctx) {
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        const imagen = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const codigo = jsQR(imagen.data, imagen.width, imagen.height, {
          inversionAttempts: 'dontInvert',
        });
        if (codigo && codigo.data) {
          this.detenerCamaraWeb();
          void this.alEscanearWeb(codigo.data);
          return;
        }
      }
    }
    this.frameId = requestAnimationFrame(() => this.leerFrame(sesion));
  }

  private async alEscanearWeb(texto: string): Promise<void> {
    await this.procesarEscaneo(texto);
  }

  private detenerCamaraWeb(): void {
    this.sesionWeb++;
    this.escaneandoWeb = false;
    this.camaraLista = false;
    if (this.frameId !== null) {
      cancelAnimationFrame(this.frameId);
      this.frameId = null;
    }
    if (this.stream) {
      this.stream.getTracks().forEach((track) => track.stop());
      this.stream = null;
    }
    if (this.videoRef?.nativeElement) {
      this.videoRef.nativeElement.srcObject = null;
    }
  }

  isDentroDelRango(): boolean {
    const R = 6371;
    const dLat = this.degreesToRadians(this.userLat - this.duocLat);
    const dLng = this.degreesToRadians(this.userLng - this.duocLng);

    const a =
      Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos(this.degreesToRadians(this.duocLat)) *
        Math.cos(this.degreesToRadians(this.userLat)) *
        Math.sin(dLng / 2) * Math.sin(dLng / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    const distancia = R * c * 1000;

    return distancia <= this.maxDistance;
  }

  degreesToRadians(degrees: number): number {
    return degrees * (Math.PI / 180);
  }

  async presentAlert(header: string, message: string): Promise<void> {
    const alert = await this.alertController.create({
      header: header,
      message: message,
      buttons: ['OK'],
    });
    await alert.present();
  }
}
