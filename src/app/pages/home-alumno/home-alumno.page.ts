import { Component, OnInit, ChangeDetectionStrategy } from '@angular/core';

@Component({
    selector: 'app-home-alumno',
    templateUrl: './home-alumno.page.html',
    styleUrls: ['./home-alumno.page.scss'],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class HomeAlumnoPage implements OnInit {

  constructor() { }

  ngOnInit() {
  }

}
