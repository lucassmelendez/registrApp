import { Component, OnInit, ChangeDetectionStrategy } from '@angular/core';

@Component({
    selector: 'app-qr-alumno',
    templateUrl: './qr-alumno.page.html',
    styleUrls: ['./qr-alumno.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class QRAlumnoPage implements OnInit {

  constructor() { }

  ngOnInit() {
  }

}
