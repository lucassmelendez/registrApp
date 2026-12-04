import { Component, OnInit, ChangeDetectionStrategy } from '@angular/core';

@Component({
    selector: 'app-presente-alumno',
    templateUrl: './presente-alumno.page.html',
    styleUrls: ['./presente-alumno.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class PresenteAlumnoPage implements OnInit {

  constructor() { }

  ngOnInit() {
  }

}
