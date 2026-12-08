# Steam Library Stats

Script en Python que analiza tu biblioteca de Steam y te arma un resumen tipo **"Steam Wrapped"**:

- Horas totales jugadas y a cuántos días seguidos equivalen
- Top de tus juegos más jugados
- Cuántos juegos nunca abriste, cuántos jugaste menos de 1 hora y cuántos llevas más de un año sin tocar
- Lo que jugaste en las últimas 2 semanas
- Horas por plataforma (Windows, Linux/Steam Deck, Mac)
- **Valor aproximado de tu biblioteca**, cuánto tienes "botado" en juegos sin abrir y **cuánto te salió cada hora de juego**

Además del resumen en la terminal, genera un `steam_wrapped.html` para abrirlo en el navegador o compartirlo.

## Requisitos

1. Python 3. No hay que instalar nada más.
2. Una **API key de Steam**: https://steamcommunity.com/dev/apikey
3. El perfil y los **"Detalles del juego"** en público. En Steam: Perfil → Editar perfil → Privacidad.

## Uso

```bash
cd steam-library-stats
cp .env.example .env      # pon tu API key y tu usuario
python steam_library_stats.py
```

Opciones:

| Opción | Qué hace |
|---|---|
| `--user NOMBRE` | Analiza otro perfil (SteamID64, nombre personalizado o link) |
| `--top 15` | Cuántos juegos mostrar en el top (por defecto 10) |
| `--country us` | País para los precios (por defecto `cl`) |
| `--no-prices` | No calcula el valor de la biblioteca (es mucho más rápido) |
| `--html archivo.html` | Cambia el nombre del HTML (`--html ""` para no generarlo) |
| `--json` | Muestra todo en JSON |

## Ojo con el valor de la biblioteca

Steam no dice cuánto pagaste por cada juego, así que el valor se calcula con el **precio actual sin descuento** de la tienda. Es una aproximación. Los juegos gratis o que ya no se venden no se cuentan.

Con bibliotecas grandes la consulta de precios puede tardar un par de minutos, porque se hace por partes para que Steam no bloquee las consultas.
