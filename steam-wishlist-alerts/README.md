# Steam Wishlist Alerts

Script en Python que revisa la **wishlist de Steam** de un usuario y envía un **correo** cuando algún juego está en descuento. Cada juego del correo trae un link a la tienda de Steam y otro a **SteamDB** para ver el historial de precios.

- Solo usa la librería estándar de Python, así que no hay que instalar nada.
- No repite avisos: guarda en `state.json` lo que ya avisó. Vuelve a avisar si el descuento sube o si el juego sale de oferta y después vuelve a entrar.
- Puede correr en tu PC o gratis en **GitHub Actions** cada 6 horas.

> **¿Por qué no lee los datos de SteamDB directamente?** SteamDB no tiene una API pública y prohíbe el scraping, así que el script obtiene la wishlist y los precios desde la API oficial de Steam. Las páginas de SteamDB se usan solo como links en el correo.

## Requisitos

1. La wishlist tiene que ser **pública**. En Steam: Perfil → Editar perfil → Privacidad → "Detalles del juego" en Público.
2. Tu **SteamID64**, que son 17 dígitos (lo puedes ver en https://steamid.io). Otra opción es usar el nombre personalizado del perfil junto con una [API key de Steam](https://steamcommunity.com/dev/apikey).
3. Una cuenta de correo con SMTP. Con Gmail tienes que activar la verificación en 2 pasos y crear una **contraseña de aplicación**.

## Uso local

```bash
cd steam-wishlist-alerts
cp .env.example .env        # completa tus datos
python wishlist_alert.py --dry-run   # prueba: muestra los descuentos sin enviar nada
python wishlist_alert.py             # envía el correo
```

Opciones:

| Opción | Qué hace |
|---|---|
| `--dry-run` | No envía correo ni guarda el estado |
| `--all` | Incluye todos los descuentos actuales, aunque ya se hayan avisado |

Para que se ejecute solo en tu PC, puedes usar cron en Linux/Mac (`0 */6 * * * cd /ruta/steam-wishlist-alerts && python3 wishlist_alert.py`) o el Programador de tareas en Windows.

## Uso con GitHub Actions (automático)

El workflow `.github/workflows/steam-wishlist-alerts.yml` se ejecuta cada 6 horas.

1. En el repo, entra a **Settings → Secrets and variables → Actions → New repository secret** y crea:
   - `STEAM_USER`
   - `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_TO`
   - Opcionales: `STEAM_API_KEY`, `SMTP_HOST` (por defecto `smtp.gmail.com`), `SMTP_PORT` (por defecto `587`), `EMAIL_FROM`
2. Opcional: en la pestaña **Variables** puedes definir `STEAM_COUNTRY` (por defecto `cl`) y `MIN_DISCOUNT` (por defecto `1`).
3. En **Settings → Actions → General → Workflow permissions**, elige **Read and write permissions** para que el workflow pueda guardar `state.json`.
4. Para probarlo, ve a la pestaña **Actions → Steam wishlist alerts → Run workflow**.

## Variables

| Variable | Obligatoria | Descripción |
|---|---|---|
| `STEAM_USER` | Sí | SteamID64 o nombre personalizado del perfil |
| `STEAM_API_KEY` | Solo si usas el nombre personalizado | API key de Steam |
| `STEAM_COUNTRY` | No | País para los precios (`cl`, `us`, `ar`…) |
| `MIN_DISCOUNT` | No | Descuento mínimo en % para avisar |
| `SMTP_HOST` / `SMTP_PORT` | No | Servidor de correo (Gmail por defecto) |
| `SMTP_USER` / `SMTP_PASSWORD` | Sí | Credenciales SMTP |
| `EMAIL_TO` | Sí | Destinatario(s), separados por coma |
| `EMAIL_FROM` | No | Remitente (por defecto `SMTP_USER`) |
