# log-top 📊

Script en **AWK** que resume un log de acceso de **Nginx o Apache** en segundos. Sirve si tienes un VPS o un servidor con páginas y quieres saber qué está pasando sin instalar nada.

```bash
awk -f log-top.awk /var/log/nginx/access.log
zcat /var/log/nginx/access.log.*.gz | awk -f log-top.awk     # logs comprimidos
awk -v TOP=20 -f log-top.awk access.log                      # top 20 en vez de 10
```

Te muestra:
- Total de peticiones, datos transferidos e IPs distintas.
- Cuántas respuestas fueron 2xx, 3xx, 4xx y 5xx, y qué porcentaje del tráfico son **bots o scripts**.
- Las IPs que más visitan y las páginas más pedidas.
- Los **errores 404** (links rotos) y los **errores 500** (algo falla en tu sitio).
- Un gráfico del tráfico por hora.
- Las **IPs que andan buscando vulnerabilidades** (`wp-login.php`, `.env`, `.git`...) para que las bloquees.

Puedes probarlo con el archivo de ejemplo: `awk -f log-top.awk ejemplo.log`

Funciona con cualquier versión de awk (gawk, mawk, la de macOS o BusyBox), así que sirve en casi cualquier servidor sin instalar nada.
