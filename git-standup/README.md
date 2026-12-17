# git-standup 🗓️

Script en **Bash** que responde la típica pregunta de la daily: **"¿qué hiciste ayer?"**. Busca todos los repositorios de git dentro de una carpeta y te muestra tus commits recientes, ordenados por proyecto.

```bash
./git-standup                    # desde el último día hábil (si es lunes, muestra desde el viernes)
./git-standup -d 7               # la última semana
./git-standup -r ~/proyectos     # buscar en otra carpeta
./git-standup -a "Ana"           # los commits de otra persona
./git-standup -m > semana.md     # en Markdown, para pegarlo en un informe
```

```
📁 codigos-random
   Mon 08 17:04  e96d14d  Agregar steam-library-stats
   Mon 08 16:58  be6f5b5  Actualizar README

📁 proyecto-ramo
   Mon 08 11:20  a1b2c3d  Arreglar el login

✔ 3 commits en 2 repositorio(s) en los últimos 1 día(s)
```

Es muy útil para llenar el registro de horas de la práctica o el informe semanal sin tener que acordarte de todo lo que hiciste.

**Instalar:** `chmod +x git-standup` y cópialo a una carpeta de tu PATH (por ejemplo `~/.local/bin`). En Windows funciona con Git Bash.

Por defecto filtra por el nombre de tu `git config user.name`.
