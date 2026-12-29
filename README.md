# Codigos-random

Cualquiera la verdad, no es como que sean serios o cosas asi, mas que nada 


## Proyectos

### steam-wishlist-alerts
Un script en Python que revisa mi wishlist de Steam y me manda un correo cuando algún juego entra en descuento, así no tengo que estar revisando a cada rato. El correo trae el porcentaje, el precio antes y después, y el link a Steam y a SteamDB para ver si de verdad es buen precio. Lo tengo corriendo solo con GitHub Actions cada 6 horas.

Las instrucciones para configurarlo están en [su README](steam-wishlist-alerts/README.md).

### terraria-world-info
Lo hice porque quería saber cuánta corrupción tenía mi mundo sin tener que ir a hablar con la Driada en la jungla. Le pasas el archivo `.wld` y te dice el % de corrupción, carmesí y bendición, y además datos del mundo como la semilla, el tamaño, la dificultad, si está en hardmode y qué jefes llevas derrotados.

Más detalles en [su README](terraria-world-info/README.md).

### steam-library-stats
Mi propio "Steam Wrapped". Revisa mi biblioteca de Steam y me dice cuántas horas llevo en total, cuáles son mis juegos más jugados, cuántos compré y nunca abrí (bastantes jaja), y cuánto me salió cada hora de juego. También arma una página HTML con el resumen para compartirla.

Más detalles en [su README](steam-library-stats/README.md).

### dupfinder
Tenía la carpeta de fotos llena de repetidas, así que hice esto en Go. Busca archivos duplicados (aunque tengan otro nombre) y te dice cuánto espacio podrías liberar. Si quieres, mueve las copias a otra carpeta para revisarlas antes de borrar.

Más detalles en [su README](dupfinder/README.md).

### dividir-cuenta
Para cuando salimos a comer y nadie sabe cuánto le toca. Cada uno paga lo que pidió, lo compartido se divide entre los que comieron y la propina se reparte proporcional. Al final copias el resumen y lo mandas al grupo de WhatsApp.

Más detalles en [su README](dividir-cuenta/README.md).

### rut-chileno
Validar RUT es algo que siempre termino necesitando, así que lo dejé listo: valida, formatea (12.345.678-5), calcula el dígito verificador y genera RUT válidos para datos de prueba. Se usa desde la terminal o como módulo.

Más detalles en [su README](rut-chileno/README.md).

### frase-clave
Generador de contraseñas tipo Diceware hecho en Rust, con palabras en español. Te da cosas como blusa-palma-perla-pecera-cabana-piano, que se recuerdan fácil pero son difíciles de adivinar. También te dice los bits de entropía.

Más detalles en [su README](frase-clave/README.md).

### examenes-a-ics
Paso mis fechas de pruebas a un CSV y esto en Ruby me genera un .ics para importarlo a Google Calendar con recordatorios unos días antes. Así no se me pasa ninguna entrega.

Más detalles en [su README](examenes-a-ics/README.md).

### tap-tempo
Un tap tempo en C: le das a una tecla al ritmo de la canción y te dice los BPM en vivo. Sirve para música, para editar videos al ritmo o simplemente por curiosidad.

Más detalles en [su README](tap-tempo/README.md).

### paleta-de-imagen
Le pasas una imagen y te saca su paleta de colores principales (con k-means). La exporta como variables CSS, Tailwind, JSON o SVG. Todo corre en el navegador, la imagen no se sube a ningún lado.

Más detalles en [su README](paleta-de-imagen/README.md).

### git-standup
Script en Bash que te muestra tus commits de ayer en todos tus repos. Lo uso para acordarme qué hice y llenar el registro de horas sin tener que revisar proyecto por proyecto.

Más detalles en [su README](git-standup/README.md).

### escalar-receta
La receta es para 8 y somos 12? Esto en Java ajusta las cantidades y las muestra en fracciones de cocina (3 3/4 tazas, no 3.75). También puede pasar tazas y cucharadas a gramos.

Más detalles en [su README](escalar-receta/README.md).

### dados-rol
Lanzador de dados para D&D en TypeScript. Entiende 1d20+5, 4d6kh3, ventaja/desventaja, dados explosivos y hasta genera las características de un personaje. Marca los críticos y las pifias.

Más detalles en [su README](dados-rol/README.md).

### log-top
Un resumen de los logs de Nginx/Apache hecho solo con AWK, para usarlo en cualquier servidor sin instalar nada. Muestra las IPs, páginas, errores, tráfico por hora y quién anda buscando vulnerabilidades.

Más detalles en [su README](log-top/README.md).

### pingmon
Para cuando el internet se corta y la compañía dice que no. Esto en Go vigila la conexión, anota cada corte y cada pico de lag, y al final te da un resumen. También sirve para saber si el lag en la partida era tuyo.

Más detalles en [su README](pingmon/README.md).

### srt-sync
Script en Perl para arreglar subtítulos desfasados. Puedes moverlos unos segundos o, si el desfase va aumentando durante la película, sincronizarlos con dos puntos de referencia.

Más detalles en [su README](srt-sync/README.md).

### cuanto-necesito
La calculadora de fin de semestre: le pones tus notas y ponderaciones y te dice cuánto necesitas para pasar el ramo, para eximirte y qué pasa si sacas un 3, un 4, un 5... Escala de 1 a 7, obvio.

Más detalles en [su README](cuanto-necesito/README.md).

### sudoku-solver
Resuelve sudokus en milisegundos con backtracking en C++, incluso el que dicen que es el más difícil del mundo. Si no quieres hacer trampa completa, también te da una pista explicando por qué va ese número.

Más detalles en [su README](sudoku-solver/README.md).

### contraste-wcag
Revisa si un color de texto se lee bien sobre un fondo según las normas de accesibilidad WCAG. Si no cumple, te sugiere el color más parecido que sí cumple.

Más detalles en [su README](contraste-wcag/README.md).

### readme-badges
Me daba lata armar los badges del README a mano, así que hice esto en Node. Revisa el proyecto y genera los badges solo: lenguaje, versión, licencia, frameworks, Docker, GitHub Actions...

Más detalles en [su README](readme-badges/README.md).

### mini-acortador
Mi propio acortador de links en un solo archivo PHP, sin base de datos. Crea links tipo tusitio.cl/cv y cuenta cuántos clics tiene cada uno.

Más detalles en [su README](mini-acortador/README.md).

### toc-markdown
Genera el índice de un archivo Markdown con links que funcionan en GitHub (incluso con tildes) y lo mantiene actualizado. Hecho en Rust.

Más detalles en [su README](toc-markdown/README.md).

### pomodoro-terminal
Un temporizador Pomodoro en la terminal, con barra de progreso y notificaciones. Guarda cuántos pomodoros haces al día y en qué, para ver cuánto estudiaste de verdad.

Más detalles en [su README](pomodoro-terminal/README.md).
