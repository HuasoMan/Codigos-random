# tap-tempo 🥁

Programa en **C** para sacar el **BPM** de una canción: le das a cualquier tecla al ritmo de la música y te muestra los pulsos por minuto en vivo. Sirve para músicos, DJs o para quien edita videos y quiere cortar al ritmo.

```bash
gcc -O2 -o tap_tempo tap_tempo.c -lm
./tap_tempo
```

```
  TAP TEMPO  ·  [cualquier tecla] pulso   [r] reiniciar   [q] salir

   128.2 BPM  Allegro     ±1.3  ▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮  (medio: 64.1 · doble: 256.4)
```

- Promedia los últimos 8 pulsos, así que si te equivocas en uno se corrige solo.
- Si dejas de tocar por más de 2 segundos, empieza de nuevo.
- Muestra el nombre clásico del tempo (Andante, Allegro...) y el BPM a la mitad y al doble, por si estabas marcando cada dos tiempos.
- Funciona en Linux, Mac y WSL.
