# pomodoro-terminal 🍅

Temporizador **Pomodoro** en **Bash**, para estudiar o trabajar por bloques sin abrir una página ni instalar una app.

```bash
./pomodoro                          # 25 min de trabajo / 5 de descanso, 4 ciclos
./pomodoro -t 50 -d 10              # bloques de 50 / 10
./pomodoro -n 2 -m "Estudiar BD"    # 2 ciclos, con etiqueta
./pomodoro -s                       # estadísticas de los últimos 7 días
```

```
🍅 Pomodoro · 25/5 min · 4 ciclos · "Estudiar BD"
Ciclo 2 de 4
  Trabajo   ████████████░░░░░░░░░░░░░░░░░░  15:12
```

- Usa una barra de progreso de colores: rojo para trabajar y verde o azul para descansar.
- Manda una **notificación del sistema** al terminar cada bloque: `notify-send` en Linux, notificaciones en macOS y un pitido en WSL.
- Cada 4 pomodoros el descanso es largo (15 min, o lo que elijas con `-l`).
- Guarda cada pomodoro en `~/.pomodoro.log`. Con `-s` ves cuánto estudiaste cada día y en qué se te fue el tiempo según la etiqueta.

**Instalar:** `chmod +x pomodoro` y cópialo a una carpeta de tu PATH. En Windows funciona con Git Bash o WSL.
