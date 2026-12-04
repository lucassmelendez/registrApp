import { Component, OnInit, ChangeDetectionStrategy } from '@angular/core';
import { NavController } from '@ionic/angular';
@Component({
    selector: 'app-intro',
    templateUrl: './intro.page.html',
    styleUrls: ['./intro.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class IntroPage implements OnInit {

  constructor(private navCtrl:NavController) { }

  ngOnInit() { 
    setTimeout(()=>{
      this.navCtrl.navigateForward(['/login']) 
    },5000)
  }

}
