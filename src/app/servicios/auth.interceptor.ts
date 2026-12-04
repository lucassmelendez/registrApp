import { Injectable } from '@angular/core';
import {
  HttpErrorResponse,
  HttpEvent,
  HttpHandler,
  HttpInterceptor,
  HttpRequest,
} from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, throwError } from 'rxjs';
import { catchError } from 'rxjs/operators';
import { environment } from 'src/environments/environment';
import { AuthService } from './auth.service';

const RUTAS_PUBLICAS = /\/auth\/(login|registro|correo-existe|restablecer)(\/|$)/;

@Injectable()
export class AuthInterceptor implements HttpInterceptor {
  private redirigiendo = false;

  constructor(private auth: AuthService, private router: Router) {}

  intercept(req: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    const esApi = req.url.startsWith(environment.apiUrl);
    if (!esApi || RUTAS_PUBLICAS.test(req.url)) {
      return next.handle(req);
    }

    const token = this.auth.getToken();
    const peticion = token
      ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } })
      : req;

    return next.handle(peticion).pipe(
      catchError((error) => {
        if (error instanceof HttpErrorResponse && error.status === 401) {
          this.sesionExpirada();
        }
        return throwError(() => error);
      })
    );
  }

  private sesionExpirada() {
    if (this.redirigiendo) {
      return;
    }
    this.redirigiendo = true;
    this.auth.clearSession();
    const url = this.router.url;
    const nav = url.startsWith('/login')
      ? Promise.resolve(true)
      : this.router.navigate(['/login']);
    nav.finally(() => (this.redirigiendo = false));
  }
}
