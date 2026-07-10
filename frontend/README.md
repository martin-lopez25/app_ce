# Frontend React

Cliente web para la consulta de productividad IMSS Bienestar.

## Desarrollo

```powershell
Set-Location .\frontend
npm install
npm run dev
```

## Build

```powershell
npm run build
```

## Integración con backend

En desarrollo, Vite reenvia `/api/*` a Django por proxy en `vite.config.js`:

- `http://127.0.0.1:8000`

La UI consume:

- `GET /api/choices/`
- `GET /api/consulta/?clues=<CLUES>`
- `GET /api/descargar/excel/?clues=<CLUES>`
- `GET /api/descargar/pptx/?clues=<CLUES>`
