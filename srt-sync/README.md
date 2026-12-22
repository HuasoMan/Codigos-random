# srt-sync 🎬

Script en **Perl** para arreglar subtítulos `.srt` que salen antes o después de lo que deberían. Le pasa a cualquiera que baja subtítulos de una versión distinta de la película.

```bash
perl srt-sync.pl pelicula.srt +2.5        # los subtítulos salen 2.5 s después
perl srt-sync.pl pelicula.srt -1.2        # los subtítulos salen 1.2 s antes
perl srt-sync.pl pelicula.srt -f 25:23.976
```

### Cuando el desfase va aumentando durante la película

Pasa cuando el subtítulo es de una versión con otros fps. Se arregla con **dos puntos de referencia**: busca un diálogo al principio y otro al final, y anota en qué segundo sale hoy el subtítulo y en qué segundo debería salir:

```bash
perl srt-sync.pl pelicula.srt -s 00:01:05,300=00:01:07,000 01:40:10,000=01:40:20,500
```

El script calcula la escala y el desfase y corrige todos los subtítulos de una vez.

- El original no se toca: el resultado queda en `pelicula.sync.srt` (o el nombre que pongas con `-o`).
- Respeta la codificación del archivo, sea UTF-8 o los Latin-1 típicos que muestran mal las tildes si los conviertes.
- Perl ya viene instalado en Linux y Mac. En Windows viene con Git Bash o con Strawberry Perl.
