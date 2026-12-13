# frase-clave 🔐

Generador de contraseñas al estilo **Diceware** escrito en **Rust**: arma frases con palabras al azar en español, como `blusa-palma-perla-pecera-cabana-piano`. Son más fáciles de recordar que `X7#kq!2p` y, si tienen suficientes palabras, también más difíciles de adivinar.

```bash
cargo run --release                  # 1 frase de 6 palabras
cargo run --release -- -n 5          # 5 frases para elegir
cargo run --release -- -p 8          # 8 palabras (más segura)
cargo run --release -- -s . -m -M    # Loco.Canario12$.Bahia.Lento...
```

| Opción | Qué hace |
|---|---|
| `-p N` | Palabras por frase (por defecto 6) |
| `-n N` | Cuántas frases generar |
| `-s X` | Separador entre palabras (por defecto `-`) |
| `-m` | Agrega un número y un símbolo, para los sitios que los exigen |
| `-M` | Pone la primera letra de cada palabra en mayúscula |

- El azar viene de `/dev/urandom` (Linux/Mac), que es seguro para contraseñas, y se elige cada palabra sin sesgo.
- Al final muestra los **bits de entropía**. Más de 60 es muy bueno.
- La lista tiene ~650 palabras sin tildes ni ñ, para escribirlas fácil en cualquier teclado. Puedes cambiarla editando `src/palabras.txt`.
