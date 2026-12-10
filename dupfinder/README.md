# dupfinder 🔍

Programa en **Go** que encuentra archivos duplicados en una carpeta: fotos repetidas, descargas que bajaste dos veces, canciones copiadas en varios lados...

Primero agrupa los archivos por tamaño y solo calcula el hash SHA-256 de los que pesan lo mismo, así que es rápido aunque tengas miles de archivos.

```bash
go run . ~/Fotos
go run . -min 100k ~/Descargas            # ignora archivos de menos de 100 KB
go run . -json ~/Musica                   # resultado en JSON
go run . -mover duplicados/ ~/Fotos       # mueve las copias a otra carpeta
```

Para compilarlo y tener un ejecutable: `go build` (en Windows genera `dupfinder.exe`).

- En cada grupo se considera "original" el archivo más antiguo.
- Con `-mover` las copias **no se borran**: se mueven a otra carpeta para que las revises antes.
- Se salta las carpetas ocultas (las que empiezan con `.`, como `.git`).
