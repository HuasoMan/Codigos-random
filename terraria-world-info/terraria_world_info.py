#!/usr/bin/env python3
"""
Terraria World Info
===================

Lee un archivo de mundo de Terraria (.wld) y muestra:

- Porcentaje de Corrupción, Carmesí y Bendición (Hallow), calculado igual
  que la Dríade: cuenta los bloques de pasto, piedra, arena, hielo y jungla
  y ve cuántos están infectados o bendecidos.
- Datos del mundo: nombre, semilla, tamaño, dificultad, semillas secretas,
  evil del mundo, si está en hardmode, jefes derrotados, etc.

Compatible con mundos de Terraria 1.4 en adelante (1.4.0 – 1.4.4.x).
Solo usa la librería estándar de Python.

Uso:
    python terraria_world_info.py                 # lista los mundos encontrados y elige uno
    python terraria_world_info.py "MiMundo.wld"   # analiza ese archivo
    python terraria_world_info.py MiMundo.wld --json
"""

from __future__ import annotations

import argparse
import json
import os
import struct
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

MIN_VERSION = 230   # Terraria 1.4.0.1

# Bloques que la Dríade usa para calcular los porcentajes (WorldGen.CountTiles)
HALLOW_TILES = {109, 116, 117, 164}        # pasto, arena, piedra perla, hielo rosado
CORRUPT_TILES = {23, 25, 112, 163}         # pasto, piedra de ébano, arena, hielo morado
CRIMSON_TILES = {199, 200, 203, 234}       # pasto, hielo rojo, piedra carmesí, arena
NEUTRAL_TILES = {1, 2, 53, 60, 161}        # piedra, pasto, arena, pasto de jungla, hielo

GAME_MODES = {0: "Clásico", 1: "Experto", 2: "Maestro", 3: "Viaje (Journey)"}

WORLD_SIZES = {4200: "Pequeño", 6400: "Mediano", 8400: "Grande"}


# --------------------------------------------------------------------------- #
# Lector binario
# --------------------------------------------------------------------------- #

class Reader:
    def __init__(self, data: bytes, pos: int = 0):
        self.data = data
        self.pos = pos

    def _unpack(self, fmt: str, size: int):
        value = struct.unpack_from(fmt, self.data, self.pos)[0]
        self.pos += size
        return value

    def byte(self) -> int:
        value = self.data[self.pos]
        self.pos += 1
        return value

    def bool(self) -> bool:
        return self.byte() != 0

    def i16(self) -> int: return self._unpack("<h", 2)
    def u16(self) -> int: return self._unpack("<H", 2)
    def i32(self) -> int: return self._unpack("<i", 4)
    def u32(self) -> int: return self._unpack("<I", 4)
    def i64(self) -> int: return self._unpack("<q", 8)
    def u64(self) -> int: return self._unpack("<Q", 8)
    def f64(self) -> float: return self._unpack("<d", 8)

    def bytes(self, n: int) -> bytes:
        value = self.data[self.pos:self.pos + n]
        self.pos += n
        return value

    def string(self) -> str:
        # .NET BinaryWriter: largo codificado como entero de 7 bits
        length, shift = 0, 0
        while True:
            b = self.byte()
            length |= (b & 0x7F) << shift
            if not b & 0x80:
                break
            shift += 7
        return self.bytes(length).decode("utf-8", errors="replace")


# --------------------------------------------------------------------------- #
# Lectura del mundo
# --------------------------------------------------------------------------- #

def read_file_header(r: Reader) -> dict:
    version = r.i32()
    if version < MIN_VERSION:
        sys.exit(f"Este mundo es de una versión muy antigua (versión de archivo {version}). "
                 "Ábrelo una vez en Terraria 1.4 para actualizarlo.")
    magic = r.bytes(7)
    if magic != b"relogic":
        sys.exit("El archivo no parece ser un mundo de Terraria (.wld).")
    file_type = r.byte()
    if file_type != 2:
        sys.exit("El archivo no es un mundo (podría ser un mapa o un personaje).")
    revision = r.u32()
    favorite = r.u64() & 1
    section_count = r.i16()
    pointers = [r.i32() for _ in range(section_count)]
    frame_count = r.i16()
    important = []
    mask, current = 0x80, 0
    for _ in range(frame_count):
        if mask == 0x80:
            current = r.byte()
            mask = 0x01
        else:
            mask <<= 1
        important.append(bool(current & mask))
    return {
        "version": version,
        "revision": revision,
        "favorite": bool(favorite),
        "pointers": pointers,
        "frame_important": important,
    }


def read_world_header(r: Reader, version: int) -> dict:
    h: dict = {}
    h["name"] = r.string()
    h["seed"] = r.string()
    r.u64()                                   # versión del generador
    h["guid"] = str(uuid.UUID(bytes_le=r.bytes(16)))
    h["id"] = r.i32()
    r.i32(); r.i32(); r.i32(); r.i32()        # bordes del mundo en píxeles
    h["height"] = r.i32()
    h["width"] = r.i32()

    h["game_mode"] = r.i32()
    secret = {}
    if version >= 222: secret["drunk world (05162020)"] = r.bool()
    if version >= 227: secret["For the worthy"] = r.bool()
    if version >= 238: secret["Celebrationmk10"] = r.bool()
    if version >= 239: secret["The Constant"] = r.bool()
    if version >= 241: secret["Not the bees"] = r.bool()
    if version >= 249: secret["Don't dig up"] = r.bool()
    if version >= 266: secret["No traps"] = r.bool()
    if version >= 267: secret["Zenith (Get fixed boi)"] = r.bool()
    h["secret_seeds"] = [name for name, on in secret.items() if on]

    ticks = r.i64() & 0x3FFFFFFFFFFFFFFF      # DateTime.ToBinary (se quitan los bits de zona horaria)
    try:
        h["created"] = (datetime(1, 1, 1, tzinfo=timezone.utc)
                        + timedelta(microseconds=ticks // 10)).strftime("%Y-%m-%d %H:%M")
    except (OverflowError, ValueError):
        h["created"] = None

    r.byte()                                  # tipo de luna
    for _ in range(3 + 4 + 3 + 4):            # treeX, treeStyle, caveBackX, caveBackStyle
        r.i32()
    r.i32(); r.i32(); r.i32()                 # fondos de hielo, jungla e infierno

    h["spawn"] = (r.i32(), r.i32())
    h["surface_level"] = r.f64()
    h["rock_level"] = r.f64()
    r.f64()                                   # hora
    r.bool()                                  # es de día
    r.i32()                                   # fase lunar
    r.bool(); r.bool()                        # luna de sangre, eclipse
    h["dungeon"] = (r.i32(), r.i32())
    h["crimson"] = r.bool()

    bosses = {}
    for name in ("Ojo de Cthulhu", "Devorador de Mundos / Cerebro de Cthulhu", "Skeletron",
                 "Abeja Reina", "El Destructor", "Los Gemelos", "Skeletron Prime",
                 "_any_mech", "Plantera", "Golem", "Rey Slime"):
        bosses[name] = r.bool()
    bosses.pop("_any_mech")
    npcs = {"Goblin Tinkerer rescatado": r.bool(), "Mago rescatado": r.bool(),
            "Mecánica rescatada": r.bool()}
    events = {"Ejército Goblin": r.bool(), "Payaso": r.bool(),
              "Legión de Escarcha": r.bool(), "Piratas": r.bool()}
    r.bool(); r.bool()                        # orbe roto, meteorito pendiente
    r.byte()                                  # orbes rotos
    h["altars_smashed"] = r.i32()
    h["hardmode"] = r.bool()
    h["bosses"] = bosses
    h["npcs"] = npcs
    h["events"] = events
    return h


def count_tiles(data: bytes, start: int, width: int, height: int,
                frame_important: list[bool], version: int,
                progress: bool = True) -> dict[int, int]:
    """Recorre todas las casillas del mundo y cuenta cuántas hay de cada tipo de bloque."""
    counts: dict[int, int] = {}
    pos = start
    n_important = len(frame_important)
    has_header4 = version >= 269
    last_report = time.time()

    for x in range(width):
        if progress and time.time() - last_report > 1:
            print(f"\r  Leyendo bloques... {x * 100 // width}%", end="", file=sys.stderr)
            last_report = time.time()
        y = 0
        while y < height:
            h1 = data[pos]; pos += 1
            h2 = h3 = 0
            if h1 & 0x01:
                h2 = data[pos]; pos += 1
                if h2 & 0x01:
                    h3 = data[pos]; pos += 1
                    if has_header4 and h3 & 0x01:
                        pos += 1              # header4: recubrimientos (no agrega datos)

            tile = -1
            if h1 & 0x02:                     # hay un bloque
                if h1 & 0x20:
                    tile = data[pos] | (data[pos + 1] << 8); pos += 2
                else:
                    tile = data[pos]; pos += 1
                if tile < n_important and frame_important[tile]:
                    pos += 4                  # frameX, frameY
                if h3 & 0x08:
                    pos += 1                  # pintura del bloque

            if h1 & 0x04:                     # pared
                pos += 1
                if h3 & 0x10:
                    pos += 1                  # pintura de la pared

            if h1 & 0x18:                     # líquido
                pos += 1

            if h3 & 0x40:                     # byte alto del tipo de pared
                pos += 1

            rle_type = (h1 & 0xC0) >> 6
            repeat = 0
            if rle_type == 1:
                repeat = data[pos]; pos += 1
            elif rle_type == 2:
                repeat = data[pos] | (data[pos + 1] << 8); pos += 2

            if tile >= 0:
                counts[tile] = counts.get(tile, 0) + 1 + repeat
            y += 1 + repeat

    if progress:
        print("\r  Leyendo bloques... 100%", file=sys.stderr)
    return counts


def biome_percentages(counts: dict[int, int]) -> dict:
    good = sum(counts.get(t, 0) for t in HALLOW_TILES)
    evil = sum(counts.get(t, 0) for t in CORRUPT_TILES)
    blood = sum(counts.get(t, 0) for t in CRIMSON_TILES)
    solid = sum(counts.get(t, 0) for t in NEUTRAL_TILES) + good + evil + blood
    if solid == 0:
        return {"hallow": 0.0, "corruption": 0.0, "crimson": 0.0}
    return {
        "hallow": round(good * 100 / solid, 1),
        "corruption": round(evil * 100 / solid, 1),
        "crimson": round(blood * 100 / solid, 1),
    }


def analyze(path: Path, progress: bool = True) -> dict:
    data = path.read_bytes()
    fh = read_file_header(Reader(data))
    version, pointers = fh["version"], fh["pointers"]

    info: dict = {"file": str(path), "file_version": version, "favorite": fh["favorite"]}
    try:
        info.update(read_world_header(Reader(data, pointers[0]), version))
    except Exception as err:  # si cambia el formato, igual intentamos calcular los biomas
        info["header_error"] = f"No se pudieron leer todos los datos del mundo: {err}"
        r = Reader(data, pointers[0])
        info["name"] = r.string()
        r.string(); r.u64(); r.bytes(16); r.i32()
        r.i32(); r.i32(); r.i32(); r.i32()
        info["height"], info["width"] = r.i32(), r.i32()

    counts = count_tiles(data, pointers[1], info["width"], info["height"],
                         fh["frame_important"], version, progress)
    info["biomes"] = biome_percentages(counts)
    info["total_blocks"] = sum(counts.values())
    return info


# --------------------------------------------------------------------------- #
# Buscar mundos y mostrar resultados
# --------------------------------------------------------------------------- #

def default_world_dirs() -> list[Path]:
    home = Path.home()
    dirs = [
        home / "Documents" / "My Games" / "Terraria" / "Worlds",
        home / "OneDrive" / "Documents" / "My Games" / "Terraria" / "Worlds",
        home / "OneDrive" / "Documentos" / "My Games" / "Terraria" / "Worlds",
        home / ".local" / "share" / "Terraria" / "Worlds",
        home / "Library" / "Application Support" / "Terraria" / "Worlds",
    ]
    # Mundos guardados en Steam Cloud
    steam_roots = [Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Steam",
                   home / ".steam" / "steam", home / "Library" / "Application Support" / "Steam"]
    for root in steam_roots:
        userdata = root / "userdata"
        if userdata.exists():
            dirs.extend(userdata.glob("*/105600/remote/worlds"))
    return [d for d in dirs if d.exists()]


def pick_world() -> Path:
    worlds = sorted({w for d in default_world_dirs() for w in d.glob("*.wld")},
                    key=lambda p: p.stat().st_mtime, reverse=True)
    if not worlds:
        sys.exit("No encontré mundos de Terraria. Pasa la ruta del archivo .wld como argumento.")
    print("Mundos encontrados:")
    for i, w in enumerate(worlds, 1):
        print(f"  {i}. {w.stem}   ({w.parent})")
    choice = input("¿Cuál quieres analizar? (número): ").strip()
    try:
        return worlds[int(choice) - 1]
    except (ValueError, IndexError):
        sys.exit("Opción no válida.")


def bar(percent: float, width: int = 30) -> str:
    filled = round(percent * width / 100)
    return "█" * filled + "░" * (width - filled)


def print_report(info: dict) -> None:
    b = info["biomes"]
    width, height = info["width"], info["height"]
    size = WORLD_SIZES.get(width, "Personalizado")

    print()
    print(f"  🌍  {info['name']}")
    print("  " + "─" * 50)
    if "seed" in info:
        print(f"  Semilla:        {info['seed']}")
    print(f"  Tamaño:         {size} ({width} x {height} bloques)")
    if "game_mode" in info:
        print(f"  Dificultad:     {GAME_MODES.get(info['game_mode'], info['game_mode'])}")
        print(f"  Evil del mundo: {'Carmesí' if info['crimson'] else 'Corrupción'}")
        print(f"  Hardmode:       {'Sí' if info['hardmode'] else 'No'}")
        if info["secret_seeds"]:
            print(f"  Semillas secretas: {', '.join(info['secret_seeds'])}")
        if info.get("created"):
            print(f"  Creado:         {info['created']} (UTC)")
        dungeon_side = "izquierda" if info["dungeon"][0] < info["spawn"][0] else "derecha"
        print(f"  Mazmorra:       a la {dungeon_side} del spawn")
        print(f"  Altares rotos:  {info['altars_smashed']}")

    print()
    print("  Biomas (como lo calcula la Dríade)")
    print(f"  Bendición  {b['hallow']:5.1f}%  {bar(b['hallow'])}")
    print(f"  Corrupción {b['corruption']:5.1f}%  {bar(b['corruption'])}")
    print(f"  Carmesí    {b['crimson']:5.1f}%  {bar(b['crimson'])}")
    evil_total = b["corruption"] + b["crimson"]
    if evil_total > b["hallow"]:
        print(f"  ⚠  El mal le gana a la bendición por {evil_total - b['hallow']:.1f} puntos.")
    if evil_total == 0 and info.get("hardmode"):
        print("  ✨ Mundo purificado: 0% de corrupción y carmesí.")

    if "bosses" in info:
        print()
        print("  Jefes derrotados")
        for name, done in info["bosses"].items():
            print(f"  {'✅' if done else '❌'} {name}")
        print()
        print("  Eventos y NPCs")
        for name, done in {**info["events"], **info["npcs"]}.items():
            print(f"  {'✅' if done else '❌'} {name}")

    if "header_error" in info:
        print(f"\n  Nota: {info['header_error']}")
    print()


def main() -> int:
    parser = argparse.ArgumentParser(description="Muestra los datos y el % de biomas de un mundo de Terraria.")
    parser.add_argument("world", nargs="?", help="Ruta al archivo .wld (si no se pasa, se buscan los mundos)")
    parser.add_argument("--json", action="store_true", help="Muestra el resultado en formato JSON")
    args = parser.parse_args()

    path = Path(args.world) if args.world else pick_world()
    if not path.exists():
        sys.exit(f"No existe el archivo: {path}")

    info = analyze(path, progress=not args.json)
    if args.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print_report(info)
    return 0


if __name__ == "__main__":
    sys.exit(main())
