import { Component, OnInit, ChangeDetectionStrategy } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { NavController, AlertController, MenuController } from '@ionic/angular';
import { PersonasService } from 'src/app/servicios/personas.service'; 
@Component({
    selector: 'app-confirm-code',
    templateUrl: './confirm-code.page.html',
    styleUrls: ['./confirm-code.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class ConfirmCodePage implements OnInit {

  codigo: string = '';
  password: string = '';
  password2: string = '';
  correo: string = ''; 

  constructor(
    private menuCtrl: MenuController,
    private route: ActivatedRoute,
    public navCtrl: NavController,
    private alertController: AlertController,
    private personasService: PersonasService 
  ) {}

  // Authentication screens have no side menu.
  ionViewWillEnter() {
    this.menuCtrl.enable(false);
  }

  ngOnInit() {
    this.correo = this.route.snapshot.queryParamMap.get('correo') ?? '';
  }

  async confirmar() {
    if (!this.correo) {
      await this.showAlert('Error', 'Falta el correo. Vuelve a solicitar el código.');
      return;
    }

    if (!/^\d{6}$/.test(this.codigo.trim())) {
      await this.showAlert('Error', 'El código debe tener 6 dígitos.');
      return;
    }

    if (!this.password || this.password.length < 6) {
      await this.showAlert('Error', 'La contraseña debe tener al menos 6 caracteres');
      return;
    }

    if (this.password !== this.password2) {
      await this.showAlert('Error', 'Las contraseñas no coinciden');
      return;
    }

    try {
      await this.personasService.confirmarRestablecimiento(this.correo, this.codigo.trim(), this.password);
      await this.showAlert('Éxito', 'Tu contraseña fue restablecida. Ya puedes iniciar sesión.');
      this.navCtrl.navigateRoot('/login');
    } catch (error) {
      await this.showAlert('Error', 'El código es inválido o ya expiró.');
    }
  }

  volver() {
    this.navCtrl.back();
  }

  async showAlert(header: string, message: string) {
    const alert = await this.alertController.create({
      header,
      message,
      buttons: ['OK']
    });
    await alert.present();
  }

}
