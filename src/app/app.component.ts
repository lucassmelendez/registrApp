import { Component, ChangeDetectionStrategy } from '@angular/core';
import { AlertController, ModalController, NavController } from '@ionic/angular';
import { MenuController } from '@ionic/angular';
import { Router } from '@angular/router';
import { AuthService } from './servicios/auth.service';

@Component({
    selector: 'app-root',
    templateUrl: 'app.component.html',
    styleUrls: ['app.component.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class AppComponent {

  constructor(
    private modalController: ModalController,
    public alertController: AlertController,
    public navCtrl: NavController,
    private menu: MenuController,
    private router: Router,
    private authService: AuthService
  ) {}

  async salir() {
    const alert = await this.alertController.create({
      header: 'Salir',
      message: '¿Quieres salir?',
      buttons: [
        {
          text: 'No',
          role: 'cancel',
          handler: () => {}
        },
        {
          text: 'Sí',
          handler: () => {
            this.authService.clearSession();
            this.navCtrl.navigateRoot('/login');
            this.menu.enable(false);
            this.menu.close(); 
          }
        }
      ]
    });

    await alert.present();
  }

  volver() {
    if (this.router.url === '/home-profe' || this.router.url === '/home-alumno') {
      this.menu.close();
    } else {
      this.navCtrl.back();
      this.menu.close();
    }
  }

  async navigateAndClose(route: string) {
    await this.menu.close('main');

    // Si el usuario no quiere ir a la página de home, navega al destino
    if (route !== '/home') {
      this.router.navigate([route]);
      return;
    }

    // The role comes from the server-validated session, not from the email domain.
    const role = this.authService.getUser()?.role;
    this.menu.close();
    if (role === 'profesor') {
      this.router.navigate(['/home-profe']);
    } else if (role === 'alumno') {
      this.router.navigate(['/home-alumno']);
    } else {
      this.router.navigate(['/login']);
    }
  }
}
