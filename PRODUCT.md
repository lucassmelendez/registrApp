# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Students (alumnos) of Duoc who register class attendance by scanning a QR code, mostly from a phone. Teachers (profesores) who review and manage attendance per subject (materia), likely from a computer as well as a phone.

## Product Purpose
RegistrAPP records class attendance with a QR scan and shows it per student and per subject. Success: a student registers attendance in seconds, and a teacher sees reliable attendance without paper lists.

## Operating Context
One codebase (Ionic + Angular, Capacitor for the mobile app) served as a responsive web app and as a mobile app. Backend is Django; Docker Compose deployment.

## Capabilities and Constraints
Roles: alumno and profesor. Login, registration, password reset by emailed code, QR attendance scan (ML Kit), attendance per subject, PDF export, student list. All user-facing copy is Spanish. Existing functionality and routes must be preserved.

## Brand Commitments
Name "RegistrAPP". Existing yellow/black identity and the animated QR on the intro splash (src/app/pages/intro).

## Evidence on Hand
Demo data in the seed (2 profesores, 4 alumnos, 3 materias). No testimonials or metrics; do not invent any.

## Product Principles
- The student's path (open, scan, confirmed) stays the shortest thing in the product.
- The teacher's view favors scanning many rows quickly over decoration.
- One product, two form factors: layout adapts to the device instead of stretching the phone layout.

## Accessibility & Inclusion
No product-specific standard established; follow sensible defaults (contrast, touch targets, keyboard use on desktop).
