# readme-badges 🛡️

Script en **Node.js** que revisa tu proyecto y genera los **badges** (escudos) para el README: lenguaje, versión, licencia, frameworks, Docker, GitHub Actions, último commit... Así no tienes que armar los links de shields.io a mano.

```bash
node readme-badges.mjs                    # analiza la carpeta actual y muestra los badges
node readme-badges.mjs ../mi-proyecto
node readme-badges.mjs --insert           # los pone en el README.md, debajo del título
node readme-badges.mjs --style for-the-badge
```

Detecta:
- **Lenguaje**, según los archivos del proyecto: `package.json`, `tsconfig.json`, `requirements.txt`, `go.mod`, `Cargo.toml`, `pom.xml`, `Gemfile`, `composer.json`...
- **Versión** del proyecto y versión de **Node** requerida.
- **Frameworks**: React, Vue, Next.js, Express, Svelte, Vite, Tailwind, Jest, Vitest.
- **Licencia** (MIT, Apache, GPL...), leyendo el archivo `LICENSE`.
- **Docker**, los **workflows de GitHub Actions** (con su estado en vivo), y el último commit y las estrellas del repo.

Con `--insert`, los badges quedan entre `<!-- badges:start -->` y `<!-- badges:end -->`. Si lo vuelves a ejecutar, se actualizan en el mismo lugar sin duplicarse.

Solo necesita Node 18 o más nuevo, sin instalar paquetes.
