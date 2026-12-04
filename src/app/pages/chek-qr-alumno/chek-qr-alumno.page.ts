// chek-qr-alumno.page.ts
import { Component, ElementRef, OnDestroy, OnInit, ViewChild } from '@angular/core';
import { Capacitor } from '@capacitor/core';
import { Barcode, BarcodeFormat, BarcodeScanner } from '@capacitor-mlkit/barcode-scanning';
import jsQR from 'jsqr';
import { AlertController , NavController} from '@ionic/angular';
import { Geolocation } from '@capacitor/geolocation';
import { campus } from 'src/environments/campus';
import { AsistenciaService } from 'src/app/servicios/asistencia.service';


@Component({
  selector: 'app-chek-qr-alumno',
  templateUrl: './chek-qr-alumno.page.html',
  styleUrls: ['./chek-qr-alumno.page.scss'],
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
  barcodes: Barcode[] = [];
  userLat: number;
  userLng: number;
  readonly duocLat: number = campus.lat;
  readonly duocLng: number = campus.lng;
  readonly maxDistance: number = campus.radioM;

  constructor(
    private alertController: AlertController,
    private asistenciaService: AsistenciaService,
    private navCtrl: NavController,
  ) {}

  ngOnInit() {
    if (!Capacitor.isNativePlatform()) {
      // En web el navegador pide el permiso de ubicación por sí mismo al escanear.
      // Si no es contexto seguro se deja el botón activo para explicar el motivo.
      this.isSupported = !!navigator.mediaDevices?.getUserMedia || !window.isSecureContext;
      return;
    }

    // Verificar si el escáner de código de barras es compatible
    BarcodeScanner.isSupported().then((result) => {
      this.isSupported = result.supported;
    });
  }

  ngOnDestroy() {
    this.detenerCamaraWeb();
  }

  ionViewWillLeave() {
    this.detenerCamaraWeb();
  }

  async scan(): Promise<void> {
    if (!Capacitor.isNativePlatform()) {
      await this.iniciarEscaneoWeb();
      return;
    }

    try {
      // La ubicación se pide antes de escanear para avisar de inmediato si el GPS está apagado.
      if (!(await this.requestLocationPermission())) {
        return;
      }

      const granted = await this.requestPermissions();
      if (!granted) {
        this.presentAlert(
          'Permiso Denegado',
          'Permite el uso de la cámara en los ajustes del celular para escanear.'
        );
        return;
      }

      if (!(await this.asegurarModuloEscaner())) {
        return;
      }

      const { barcodes } = await BarcodeScanner.scan();
      this.barcodes.push(...barcodes);

      await this.procesarEscaneados();
    } catch (error) {
      const mensaje = String((error as { message?: string } | null)?.message ?? error);
      if (mensaje.toLowerCase().includes('canceled')) {
        return; // El usuario cerró el escáner.
      }
      console.error('Error al escanear:', error);
      this.presentAlert('Error', `No se pudo abrir el escáner. ${mensaje}`);
    }
  }

  /** En Android el escáner necesita un módulo de Google Play Services; se descarga la primera vez. */
  private async asegurarModuloEscaner(): Promise<boolean> {
    if (Capacitor.getPlatform() !== 'android') {
      return true;
    }
    const { available } = await BarcodeScanner.isGoogleBarcodeScannerModuleAvailable();
    if (available) {
      return true;
    }

    this.presentAlert(
      'Preparando el escáner',
      'Se está descargando un componente de Google. Necesitas internet; vuelve a pulsar Escanear en unos segundos.'
    );
    await BarcodeScanner.installGoogleBarcodeScannerModule();
    return false;
  }

  private async procesarEscaneados(): Promise<void> {
    const correosEscaneados = this.barcodes.map((barcode) => barcode.displayValue);
    this.asistenciaService.actualizarCorreosEscaneados(correosEscaneados);

    const ubicacionOk = await this.obtenerUbicacion();
    if (!ubicacionOk && !Capacitor.isNativePlatform()) {
      return;
    }
    if (this.isDentroDelRango()) {
      this.presentAlert('Ubicación Correcta', 'Estás dentro del edificio de DuocUC');
      this.navCtrl.navigateForward(['/check-alumn']);
    } else {
      this.presentAlert('Fuera de Rango', 'Estás fuera del rango del edificio de DuocUC.');
    }
  }

  async requestPermissions(): Promise<boolean> {
    const { camera } = await BarcodeScanner.requestPermissions();
    return camera === 'granted' || camera === 'limited';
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
      return 'Permiso de cámara denegado. Actívalo en la configuración del navegador.';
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
    const barcode = {
      format: BarcodeFormat.QrCode,
      rawValue: texto,
      displayValue: texto,
    } as unknown as Barcode;
    this.barcodes.push(barcode);
    await this.procesarEscaneados();
  }

  private detenerCamaraWeb(): void {
    this.sesionWeb++;
    this.escaneandoWeb = false;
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
