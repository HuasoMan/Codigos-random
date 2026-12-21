# pingmon 📶

Programa en **Go** que vigila tu conexión a internet y anota **cada corte y cada pico de lag**. Sirve para tener pruebas cuando reclamas a tu compañía de internet, o para saber si el lag en la partida era tu conexión o el servidor.

```bash
go run .                                     # vigila 1.1.1.1, 8.8.8.8 y google.com cada 1 s
go run . -cada 2s -lag 150ms -csv red.csv    # guarda todo en un CSV
go run . -host 192.168.1.1:80                # vigila tu router (para ver si el problema es el WiFi)
```

```
Vigilando 1.1.1.1:443,8.8.8.8:443,google.com:443 cada 1s (lag > 200ms). Ctrl+C para terminar.

21:14:03  🟡 Pico de lag: 412 ms
21:20:41  🔴 SIN INTERNET
21:21:15  🟢 Volvió la conexión (estuvo caída 34s)
21:25:02  23 ms  (3/3 responden)
```

Al cerrar con Ctrl+C muestra un resumen: latencia mediana, p95, cantidad de cortes y el tiempo total que estuviste sin conexión.

- **No necesita permisos de administrador**: mide cuánto tarda en abrir una conexión TCP en vez de hacer un ping normal.
- Solo cuenta un corte cuando **ningún** host responde, así que una página caída no se confunde con que se cayó tu internet.
- Con `-csv` puedes graficar el CSV después en Excel o Google Sheets.
- Compílalo con `go build` para tener un ejecutable y dejarlo corriendo.
