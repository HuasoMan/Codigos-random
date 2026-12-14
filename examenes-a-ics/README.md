# examenes-a-ics 📚

Script en **Ruby** que convierte una planilla (CSV) con tus pruebas, entregas y presentaciones en un archivo **`.ics`**. Ese archivo lo importas a Google Calendar, Outlook o al calendario del celular, y quedan todas las fechas con **recordatorios automáticos**.

```bash
ruby examenes_a_ics.rb ejemplo.csv
ruby examenes_a_ics.rb fechas.csv --avisos 7,3,1    # avisos 7, 3 y 1 día antes
ruby examenes_a_ics.rb fechas.csv -o semestre.ics --duracion 120
```

El CSV se puede armar en Excel o Google Sheets y exportar como CSV:

| ramo | tipo | fecha | hora | lugar | nota |
|---|---|---|---|---|---|
| Bases de Datos | Prueba 2 | 2026-12-15 | 10:00 | Sala 204 | Entra todo |
| Redes | Entrega | 18-12-2026 | 23:59 | | Subir a la plataforma |

- La fecha puede ir como `2026-12-15` o `15-12-2026`.
- Si no pones hora, queda como evento de día completo.
- Al terminar te muestra cuántos días faltan para cada evaluación.
- Si vuelves a importar el archivo después de cambiar algo, los eventos no se duplican, porque cada uno tiene un ID fijo.

**Importarlo en Google Calendar:** Configuración → Importar y exportar → Importar → elige el `.ics`.
