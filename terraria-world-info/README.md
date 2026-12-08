# Terraria World Info

Script en Python que lee el archivo `.wld` de un mundo de Terraria y te muestra:

- **% de Bendición, Corrupción y Carmesí**, calculado con los mismos bloques que usa la Dríade: pasto, piedra, arena, hielo y pasto de jungla.
- **Datos del mundo**: nombre, semilla, tamaño, dificultad, evil del mundo, hardmode, semillas secretas, fecha de creación, lado de la mazmorra y altares rotos.
- **Progreso**: jefes derrotados, eventos completados y NPCs rescatados.

Funciona con mundos de **Terraria 1.4 en adelante** y no hay que instalar nada, solo Python 3.

## Uso

```bash
python terraria_world_info.py
```

Si lo ejecutas así, busca tus mundos en las carpetas normales de Terraria y de Steam Cloud y te pregunta cuál analizar. También le puedes pasar la ruta del archivo:

```bash
python terraria_world_info.py "C:\Users\TuUsuario\Documents\My Games\Terraria\Worlds\MiMundo.wld"
python terraria_world_info.py MiMundo.wld --json   # el resultado en JSON
```

En un mundo grande tarda unos segundos, porque recorre todos los bloques.

### ¿Dónde están mis mundos?

| Sistema | Carpeta |
|---|---|
| Windows | `Documentos\My Games\Terraria\Worlds` |
| Linux | `~/.local/share/Terraria/Worlds` |
| Mac | `~/Library/Application Support/Terraria/Worlds` |
| Steam Cloud | `Steam\userdata\<tu id>\105600\remote\worlds` |

## Ejemplo

```
  🌍  Mi Mundo
  ──────────────────────────────────────────────────
  Semilla:        12345
  Tamaño:         Grande (8400 x 2400 bloques)
  Dificultad:     Experto
  Evil del mundo: Corrupción
  Hardmode:       Sí

  Biomas (como lo calcula la Dríade)
  Bendición   18.0%  █████░░░░░░░░░░░░░░░░░░░░░░░░░
  Corrupción  12.0%  ████░░░░░░░░░░░░░░░░░░░░░░░░░░
  Carmesí      0.0%  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░

  Jefes derrotados
  ✅ Ojo de Cthulhu
  ❌ Plantera
  ...
```

## Notas

- Lo mejor es analizar el mundo con Terraria cerrado o después de guardar, porque el archivo solo se actualiza cuando el juego guarda.
- El porcentaje puede variar un poco respecto del que te dice la Dríade en el juego, porque ella redondea a números enteros.
