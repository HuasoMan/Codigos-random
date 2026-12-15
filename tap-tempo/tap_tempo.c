/*
 * tap-tempo: calcula el BPM (pulsos por minuto) de una canción
 * presionando una tecla al ritmo de la música.
 *
 * Compilar:  gcc -O2 -o tap_tempo tap_tempo.c -lm
 * Usar:      ./tap_tempo
 *
 * Controles:
 *   cualquier tecla  -> marcar un pulso
 *   r                -> reiniciar
 *   q                -> salir
 *
 * Usa los últimos 8 pulsos para el promedio, así puedes corregir si te
 * equivocas. Si pasan más de 2 segundos sin tocar, empieza de nuevo.
 * Funciona en Linux y Mac (usa termios).
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

#define MAX_TAPS 8
#define RESET_SEG 2.0

static struct termios original;

static void restaurar_terminal(void) { tcsetattr(STDIN_FILENO, TCSANOW, &original); }

static void modo_crudo(void) {
    struct termios t;
    tcgetattr(STDIN_FILENO, &original);
    atexit(restaurar_terminal);
    t = original;
    t.c_lflag &= ~(ICANON | ECHO); /* leer tecla por tecla, sin eco */
    tcsetattr(STDIN_FILENO, TCSANOW, &t);
}

static double ahora(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Nombres de tempo clásicos (aproximados) */
static const char *nombre_tempo(double bpm) {
    if (bpm < 60) return "Largo";
    if (bpm < 76) return "Adagio";
    if (bpm < 108) return "Andante";
    if (bpm < 120) return "Moderato";
    if (bpm < 168) return "Allegro";
    if (bpm < 200) return "Presto";
    return "Prestissimo";
}

static void dibujar(int n, double bpm, double desv) {
    printf("\r\033[K");
    if (n < 2) {
        printf("  🥁 Toca una tecla al ritmo... (%d)", n);
    } else {
        int largo = (int)(bpm / 8);
        if (largo > 30) largo = 30;
        printf("  %6.1f BPM  %-11s ±%.1f  ", bpm, nombre_tempo(bpm), desv);
        for (int i = 0; i < largo; i++) printf("▮");
        printf("  (medio: %.1f · doble: %.1f)", bpm / 2, bpm * 2);
    }
    fflush(stdout);
}

int main(void) {
    double taps[MAX_TAPS];
    int n = 0;

    if (!isatty(STDIN_FILENO)) {
        fprintf(stderr, "Ejecuta tap_tempo directamente en una terminal.\n");
        return 1;
    }
    modo_crudo();
    printf("\n  TAP TEMPO  ·  [cualquier tecla] pulso   [r] reiniciar   [q] salir\n\n");
    dibujar(0, 0, 0);

    for (;;) {
        int c = getchar();
        if (c == EOF || c == 'q' || c == 'Q') break;
        if (c == 'r' || c == 'R') {
            n = 0;
            dibujar(0, 0, 0);
            continue;
        }

        double t = ahora();
        if (n > 0 && t - taps[(n - 1) % MAX_TAPS] > RESET_SEG) n = 0;
        taps[n % MAX_TAPS] = t;
        n++;

        int usados = n < MAX_TAPS ? n : MAX_TAPS;
        if (usados < 2) {
            dibujar(n, 0, 0);
            continue;
        }

        /* Intervalos entre pulsos consecutivos (en orden cronológico) */
        double intervalos[MAX_TAPS - 1], suma = 0;
        int k = 0;
        for (int i = n - usados; i < n - 1; i++) {
            intervalos[k] = taps[(i + 1) % MAX_TAPS] - taps[i % MAX_TAPS];
            suma += intervalos[k++];
        }
        double prom = suma / k, var = 0;
        for (int i = 0; i < k; i++) var += (intervalos[i] - prom) * (intervalos[i] - prom);
        double bpm = 60.0 / prom;
        double desv_bpm = k > 1 ? bpm * sqrt(var / k) / prom : 0;
        dibujar(n, bpm, desv_bpm);
    }
    printf("\n\n  ¡Chao! 🎵\n");
    return 0;
}
