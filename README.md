# app_ce

Proyecto full stack con:
- Backend: Django (API en `/api/*`)
- Frontend: React + Vite

## Estructura

- `backend/`: API Django y datos parquet/pptx
- `frontend/`: interfaz web React
- `render.yaml`: blueprint para desplegar ambos servicios en Render

## Flujo recomendado: Git -> Render

1. Sube primero el repo a GitHub.
2. En Render, crea servicio desde `render.yaml` (Blueprint).
3. Ajusta los valores de dominio si Render te asigna subdominios diferentes.

## Variables de entorno

Backend (ver `backend/.env.example`):
- `SECRET_KEY`
- `DEBUG`
- `ALLOWED_HOSTS`
- `CORS_ALLOWED_ORIGINS`
- `CSRF_TRUSTED_ORIGINS`

Frontend (ver `frontend/.env.example`):
- `VITE_API_URL`

## Desarrollo local

Backend:
- `cd backend`
- `python -m venv .venv`
- `pip install -r requirements.txt`
- `python manage.py runserver`

Frontend:
- `cd frontend`
- `npm install`
- `npm run dev`

El `vite.config.js` ya incluye proxy de desarrollo para `/api` hacia Django local.