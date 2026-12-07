# Soporte TI · Mesa de Ayuda Local y Préstamo de Hardware

Aplicación web para despliegue en servidor local con **FastAPI**, **PostgreSQL**, **SvelteKit** y **Docker Compose**.

## Características principales
- **Tickets sin perfil**: cualquier empleado puede solicitar periféricos (mouse, auriculares, cables) o soporte general sin iniciar sesión, recibiendo un código único (`TCK-...`) para consultar el avance en `/seguir`.
- **Tickets con perfil**: categorías sensibles (accesos/VPN, licencias, equipamiento principal) requieren iniciar sesión con perfil de empleado.
- **Panel de Sistemas**: vista global de tickets con filtros, asignación de técnicos, comentarios públicos, notas internas y flujo de estados (`pendiente` → `aprobado` → `cumplido`).
- **Seguimiento de hardware prestado**: catálogo de piezas (`disponible`, `prestado`, `mantenimiento`, `baja`), registro de préstamos vinculados o no a tickets, alertas de vencimiento y registro de devoluciones.

## Despliegue rápido con Docker

1. Copiar el archivo de variables de entorno y ajustar credenciales:
   ```bash
   cp .env.example .env
   ```
2. Levantar todos los servicios (PostgreSQL, FastAPI + Alembic, SvelteKit, Nginx):
   ```bash
   docker compose up -d --build
   ```
3. Abrir en el navegador:
   - Portal: `http://localhost:8080` (o la IP del servidor local en la red de la empresa)
   - Usuario administrador inicial (configurable en `.env`): `admin@empresa.local` / `Admin1234!`

## Desarrollo y Pruebas Locales

### Backend
```bash
cd backend
uv sync
.venv/bin/pytest -v
```

### Frontend
```bash
cd frontend
npm install
npm run check
npm run build
```
