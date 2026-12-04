import { NgModule } from '@angular/core';
import { PreloadAllModules, RouterModule, Routes } from '@angular/router';
import { alumnoGuard, autenticadoGuard, profesorGuard, sinSesionGuard } from './guards/auth.guard';

const routes: Routes = [
  {
    path: 'home',
    canActivate: [autenticadoGuard],
    loadChildren: () => import('./pages/home/home.module').then( m => m.HomePageModule)
  },
  {
    path: '',
    redirectTo: 'intro',
    pathMatch: 'full'
  },
  {
    path: 'intro',
    canActivate: [sinSesionGuard],
    loadChildren: () => import('./pages/intro/intro.module').then( m => m.IntroPageModule)
  },
  {
    path: 'login',
    canActivate: [sinSesionGuard],
    loadChildren: () => import('./pages/login/login.module').then( m => m.LoginPageModule)
  },
  {
    path: 'register',
    loadChildren: () => import('./pages/register/register.module').then( m => m.RegisterPageModule)
  },
  {
    path: 'env-correo',
    loadChildren: () => import('./pages/env-correo/env-correo.module').then( m => m.EnvCorreoPageModule)
  },
  {
    path: 'confirm-code',
    loadChildren: () => import('./pages/confirm-code/confirm-code.module').then( m => m.ConfirmCodePageModule)
  },
  {
    path: 'home-alumno',
    canActivate: [alumnoGuard],
    loadChildren: () => import('./pages/home-alumno/home-alumno.module').then( m => m.HomeAlumnoPageModule)
  },
  {
    path: 'home-profe',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/home-profe/home-profe.module').then( m => m.HomeProfePageModule),
  },
  {
    path: 'asistencia-alumn',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/asistencia-alumn/asistencia-alumn.module').then( m => m.AsistenciaAlumnPageModule)
  },
  {
    path: 'qr-alumno',
    canActivate: [alumnoGuard],
    loadChildren: () => import('./pages/qr-alumno/qr-alumno.module').then( m => m.QRAlumnoPageModule)
  },
  {
    path: 'chek-qr-alumno',
    canActivate: [alumnoGuard],
    loadChildren: () => import('./pages/chek-qr-alumno/chek-qr-alumno.module').then( m => m.ChekQRAlumnoPageModule)
  },
  {
    path: 'presente-alumno',
    canActivate: [alumnoGuard],
    loadChildren: () => import('./pages/presente-alumno/presente-alumno.module').then( m => m.PresenteAlumnoPageModule)
  },
  {
    path: 'cursos-qr',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/cursos-qr/cursos-qr.module').then( m => m.CursosQRPageModule)
  },
  {
    path: 'cursos-lista',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/cursos-lista/cursos-lista.module').then( m => m.CursosListaPageModule)
  },
  {
    path: 'cursos-informe',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/cursos-informe/cursos-informe.module').then( m => m.CursosInformePageModule)
  },
  {
    path: 'informe',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/informe/informe.module').then( m => m.InformePageModule)
  },
  {
    path: 'qr-profe',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/qr-profe/qr-profe.module').then( m => m.QrProfePageModule)
  },
  {
    path: 'por-asistencia-curso',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/por-asistencia-curso/por-asistencia-curso.module').then( m => m.PorAsistenciaCursoPageModule)
  },
  {
    path: 'materia-alumn',
    canActivate: [alumnoGuard],
    loadChildren: () => import('./pages/materia-alumn/materia-alumn.module').then( m => m.MateriaAlumnPageModule)
  },
  {
    path: 'chek-qr-alumn',
    canActivate: [alumnoGuard],
    loadChildren: () => import('./pages/chek-qr-alumno/chek-qr-alumno.module').then( m => m.ChekQRAlumnoPageModule)
  },
  {
    path: 'check-alumn',
    canActivate: [alumnoGuard],
    loadChildren: () => import('./pages/check-alumn/check-alumn.module').then( m => m.CheckAlumnPageModule)
  },
  {
    path: 'asis-alumn',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/asis-alumn/asis-alumn.module').then( m => m.AsisAlumnPageModule)
  },  
  {
    path: 'crudpersona',
    canActivate: [profesorGuard],
    loadChildren: () => import('./pages/crudpersona/crudpersona.module').then( m => m.CrudpersonaPageModule)
  },
  {/*esto debe ir al final*/
    path: '**',
    loadChildren: () => import('./pages/notfound/notfound.module').then( m => m.NotfoundPageModule)
  }, 


];

@NgModule({
  imports: [
    RouterModule.forRoot(routes, { preloadingStrategy: PreloadAllModules })
  ],
  exports: [RouterModule]
})
export class AppRoutingModule { }
