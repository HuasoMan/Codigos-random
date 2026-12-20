#!/usr/bin/awk -f
# log-top: resumen rápido de un log de acceso de Nginx o Apache (formato "combined").
# Responde en segundos: ¿quién me visita?, ¿qué páginas?, ¿cuántos errores?,
# ¿hay bots o alguien escaneando el sitio?
#
# Uso:
#   awk -f log-top.awk /var/log/nginx/access.log
#   zcat access.log.*.gz | awk -f log-top.awk
#   awk -v TOP=20 -f log-top.awk access.log      # mostrar top 20
#
# Funciona con cualquier awk (mawk, gawk, BusyBox, el de macOS).

BEGIN {
    if (TOP == "") TOP = 10
    # Rutas típicas que buscan los bots que escanean vulnerabilidades
    sospechoso = "(wp-login|wp-admin|xmlrpc|\\.env|\\.git/|phpmyadmin|/cgi-bin/|\\.php$|/admin|/boaform|/actuator)"
}

# Formato: IP - usuario [fecha] "MÉTODO RUTA PROTOCOLO" estado bytes "referer" "user-agent"
{
    total++
    ip = $1
    split($0, comillas, "\"")
    split(comillas[2], peticion, " ")
    metodo = peticion[1]; ruta = peticion[2]
    sub(/\?.*/, "", ruta)                      # sin parámetros de consulta
    split(comillas[3], resto, " ")
    estado = resto[1]; bytes = resto[2]
    agente = comillas[6]

    if (match($0, /\[[0-9]+\/[A-Za-z]+\/[0-9]+:[0-9]+/)) {
        hora = substr($0, RSTART + RLENGTH - 2, 2)
        por_hora[hora]++
        if (primera == "") primera = substr($0, RSTART + 1, RLENGTH - 4)
        ultima = substr($0, RSTART + 1, RLENGTH - 4)
    }

    por_ip[ip]++
    por_ruta[ruta]++
    por_estado[estado]++
    clase = substr(estado, 1, 1) "xx"
    por_clase[clase]++
    if (bytes ~ /^[0-9]+$/) total_bytes += bytes

    if (estado ~ /^404$/) no_encontrado[ruta]++
    if (estado ~ /^5/) errores_servidor[ruta]++
    if (ruta ~ sospechoso) { escaneo[ip]++; escaneos++ }

    a = tolower(agente)
    if (a ~ /bot|crawler|spider|slurp|curl|wget|python-requests|go-http|scrapy|headless/) bots++
}

function barra(n, max,    largo, s, i) {
    largo = (max > 0) ? int(n * 30 / max + 0.5) : 0
    s = ""
    for (i = 0; i < largo; i++) s = s "#"
    return s
}

function humano(b) {
    if (b >= 1073741824) return sprintf("%.1f GB", b / 1073741824)
    if (b >= 1048576) return sprintf("%.1f MB", b / 1048576)
    if (b >= 1024) return sprintf("%.1f KB", b / 1024)
    return b " B"
}

# Imprime el top N de un arreglo (ordenamiento por selección: funciona en cualquier awk)
function top(arr, titulo, n,    k, usados, i, mejor, mejor_k, max) {
    printf "\n== %s ==\n", titulo
    split("", usados)
    max = 0
    for (i = 1; i <= n; i++) {
        mejor = -1; mejor_k = ""
        for (k in arr) if (!(k in usados) && arr[k] > mejor) { mejor = arr[k]; mejor_k = k }
        if (mejor < 0) break
        usados[mejor_k] = 1
        if (i == 1) max = mejor
        printf "  %7d  %-45s %s\n", mejor, substr(mejor_k, 1, 45), barra(mejor, max)
    }
    if (max == 0) print "  (nada)"
}

END {
    if (total == 0) { print "El log está vacío o no tiene el formato esperado."; exit 1 }
    printf "Peticiones: %d   ·   Transferido: %s   ·   IPs distintas: %d\n", total, humano(total_bytes), length_ip()
    if (primera != "") printf "Días: del %s al %s\n", primera, ultima
    printf "Respuestas: 2xx %d · 3xx %d · 4xx %d · 5xx %d   ·   Bots/scripts: %d (%.1f%%)\n",
        por_clase["2xx"], por_clase["3xx"], por_clase["4xx"], por_clase["5xx"], bots, bots * 100 / total

    top(por_ip, "IPs que más visitan", TOP)
    top(por_ruta, "Páginas más pedidas", TOP)
    top(no_encontrado, "Errores 404 (links rotos o escaneos)", TOP)
    top(errores_servidor, "Errores 5xx del servidor", TOP)

    printf "\n== Tráfico por hora ==\n"
    max = 0
    for (h in por_hora) if (por_hora[h] > max) max = por_hora[h]
    for (h = 0; h < 24; h++) {
        hh = sprintf("%02d", h)
        if (hh in por_hora) printf "  %s:00  %7d  %s\n", hh, por_hora[hh], barra(por_hora[hh], max)
    }

    if (escaneos > 0) {
        top(escaneo, "⚠ IPs buscando vulnerabilidades (wp-login, .env, .git...)", 5)
        print "  -> Considera bloquearlas con el firewall o fail2ban."
    }
}

function length_ip(    k, n) { n = 0; for (k in por_ip) n++; return n }
