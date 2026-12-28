# toc-markdown 📑

Herramienta en **Rust** que genera el **índice (tabla de contenidos)** de un archivo Markdown y lo mantiene actualizado. Los links funcionan en GitHub, incluso con tildes, ñ y títulos repetidos.

```bash
cargo build --release
./target/release/toc-markdown README.md              # muestra el índice
./target/release/toc-markdown README.md --insert     # lo inserta o actualiza en el archivo
./target/release/toc-markdown README.md --min 2 --max 3
./target/release/toc-markdown README.md --check      # avisa si el índice quedó viejo (para CI)
```

Resultado:

```markdown
<!-- toc -->
- [Instalación](#instalación)
  - [Requisitos (Node.js)](#requisitos-nodejs)
- [Configuración](#configuración)
  - [Año y señal](#año-y-señal)
<!-- tocstop -->
```

- Si el archivo no tiene marcadores, el índice se pone debajo del título principal. Si ya los tiene, se reemplaza lo que hay entre `<!-- toc -->` y `<!-- tocstop -->`.
- Ignora los `#` que están dentro de bloques de código.
- Limpia links, negritas y código de los títulos.
- `--check` devuelve error si el índice no coincide con los títulos. Sirve para que GitHub Actions avise cuando alguien olvidó actualizarlo.
