# Verificación funcional con Playwright

La suite automatiza el recorrido funcional desde el navegador: catálogo, producto, carrito, checkout y confirmación. Usa una sesión de navegador aislada y no inicia, detiene ni deshabilita servicios; el sistema debe estar desplegado y disponible.

## Requisitos

- Node.js y npm.
- Online Boutique desplegado con los servicios requeridos activos.
- URL del frontend accesible desde el equipo donde se ejecutan las pruebas.

## Instalación

Desde esta carpeta (`tests/verificacion`):

```powershell
npm ci
npx playwright install chromium
```

## Ejecución

En PowerShell, configura la URL del frontend y ejecuta la suite:

```powershell
$env:BASE_URL = "http://localhost:8080"
npm test
```

Si `BASE_URL` no se define, se usa `http://127.0.0.1:8080`. La prueba utiliza los valores de demostración del formulario; ejecútala solo contra un entorno de verificación, no contra una tienda en producción.

El caso `TC-SYS-01` recorre FR-01 a FR-05 en una misma sesión. Ante un fallo, Playwright conserva traza, captura y video en `test-results/`; el reporte HTML se genera en `playwright-report/` y se abre con:

```powershell
npm run report
```
