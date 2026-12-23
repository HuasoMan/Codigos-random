#!/usr/bin/env python3
"""
cuanto-necesito: calcula qué nota necesitas en las evaluaciones que te
quedan para aprobar un ramo (escala chilena 1.0 a 7.0).

Uso:
    python cuanto_necesito.py                 # modo interactivo
    python cuanto_necesito.py ramo.txt        # lee las notas desde un archivo
    python cuanto_necesito.py ramo.txt --aprobacion 4.0 --examen 30 --eximicion 5.5

Formato del archivo (una evaluación por línea:  nombre, ponderación %, nota):
    Prueba 1, 25, 4.8
    Prueba 2, 25, 3.9
    Tareas,   20, 6.2
    Prueba 3, 30,          <- sin nota = todavía no la das

Si el ramo tiene examen, --examen indica cuánto pesa (en %) en la nota final,
y --eximicion la nota de presentación con la que te eximes.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

NOTA_MIN, NOTA_MAX = 1.0, 7.0


def leer_archivo(ruta: Path) -> list[tuple[str, float, float | None]]:
    evaluaciones = []
    for n, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
        linea = linea.split("#")[0].strip()
        if not linea:
            continue
        partes = [p.strip() for p in linea.split(",")]
        if len(partes) < 2:
            sys.exit(f"Línea {n}: usa el formato 'nombre, ponderación, nota'")
        nombre = partes[0]
        peso = float(partes[1].replace("%", "").replace(",", "."))
        nota = float(partes[2].replace(",", ".")) if len(partes) > 2 and partes[2] else None
        if nota is not None and not NOTA_MIN <= nota <= NOTA_MAX:
            sys.exit(f"Línea {n}: la nota {nota} está fuera de la escala 1.0 - 7.0")
        evaluaciones.append((nombre, peso, nota))
    return evaluaciones


def preguntar() -> list[tuple[str, float, float | None]]:
    print("Ingresa tus evaluaciones. Deja el nombre vacío para terminar.\n")
    evaluaciones = []
    while True:
        nombre = input(f"Evaluación {len(evaluaciones) + 1} (nombre): ").strip()
        if not nombre:
            break
        peso = float(input("  Ponderación (%): ").replace("%", "").replace(",", "."))
        nota_txt = input("  Nota (Enter si aún no la tienes): ").strip().replace(",", ".")
        evaluaciones.append((nombre, peso, float(nota_txt) if nota_txt else None))
    return evaluaciones


def color(nota: float) -> str:
    if not sys.stdout.isatty():
        return f"{nota:.1f}"
    codigo = "32" if nota >= 4.0 else "31"
    return f"\033[{codigo}m{nota:.1f}\033[0m"


def analizar(evaluaciones, aprobacion: float, examen: float, eximicion: float | None) -> None:
    peso_total = sum(p for _, p, _ in evaluaciones)
    if abs(peso_total - 100) > 0.01:
        print(f"⚠ Las ponderaciones suman {peso_total:g}%, no 100%. Se ajustan proporcionalmente.\n")

    hechas = [(n, p, x) for n, p, x in evaluaciones if x is not None]
    pendientes = [(n, p) for n, p, x in evaluaciones if x is None]
    peso_hecho = sum(p for _, p, _ in hechas)
    peso_pend = sum(p for _, p in pendientes)
    acumulado = sum(p * x for _, p, x in hechas)  # suma de peso*nota

    print("Tus notas:")
    for n, p, x in evaluaciones:
        print(f"  {n:<20} {p:>5g}%   {color(x) if x is not None else '  —'}")

    if hechas:
        print(f"\nPromedio actual (de lo que llevas): {color(acumulado / peso_hecho)}")

    e = examen / 100

    def con_examen(presentacion: float) -> str:
        """Qué nota necesitas en el examen con esta nota de presentación."""
        if eximicion and presentacion >= eximicion:
            return "te eximes del examen 🎉"
        nec = (aprobacion - presentacion * (1 - e)) / e
        if nec <= NOTA_MIN:
            return "apruebas con cualquier nota en el examen"
        if nec > NOTA_MAX:
            return "no alcanzas a aprobar ni con un 7.0 en el examen"
        return f"necesitas un {color(nec)} en el examen"

    if not pendientes:
        final = acumulado / peso_hecho
        if examen:
            print(f"\nNota de presentación: {color(final)}  →  {con_examen(final)}")
        else:
            print(f"\nNota final: {color(final)}  →  {'APROBADO ✅' if final >= aprobacion else 'REPROBADO ❌'}")
        return

    total = peso_hecho + peso_pend
    def necesaria(meta: float) -> float:
        return (meta * total - acumulado) / peso_pend

    print(("\nPara tu nota de presentación, necesitas" if examen else "\nLo que necesitas") + " en promedio en lo que te queda "
          f"({', '.join(n for n, _ in pendientes)} = {peso_pend:g}%):")
    metas = [] if examen else [("aprobar", aprobacion)]
    if examen and eximicion:
        metas.append(("eximirte", eximicion))
    metas += [("un 5.0", 5.0), ("un 6.0", 6.0)]
    for nombre, meta in metas:
        nec = necesaria(meta)
        if nec <= NOTA_MIN:
            texto = "ya lo tienes asegurado 😎"
        elif nec > NOTA_MAX:
            texto = f"imposible (necesitarías un {nec:.1f})"
        else:
            texto = color(nec)
        print(f"  • Para {nombre:<9} ({meta:.1f}): {texto}")

    # Escenarios rápidos
    print("\nSi en lo que queda sacas...")
    for nota in (3.0, 4.0, 5.0, 6.0, 7.0):
        final = (acumulado + nota * peso_pend) / total
        if examen:
            print(f"  {nota:.1f}  →  te presentas con {color(final)}: {con_examen(final)}")
        else:
            print(f"  {nota:.1f}  →  terminas con {color(final)} {'✅' if final >= aprobacion else '❌'}")


def main() -> int:
    parser = argparse.ArgumentParser(description="¿Cuánto necesito para aprobar? (escala 1 a 7)")
    parser.add_argument("archivo", nargs="?", help="archivo con las evaluaciones (si no, modo interactivo)")
    parser.add_argument("--aprobacion", type=float, default=4.0, help="nota mínima para aprobar (default 4.0)")
    parser.add_argument("--examen", type=float, default=0, help="ponderación del examen en %% (si hay)")
    parser.add_argument("--eximicion", type=float, default=None, help="nota de presentación para eximirse")
    args = parser.parse_args()

    evaluaciones = leer_archivo(Path(args.archivo)) if args.archivo else preguntar()
    if not evaluaciones:
        print("No ingresaste evaluaciones.")
        return 1
    print()
    analizar(evaluaciones, args.aprobacion, args.examen, args.eximicion)
    return 0


if __name__ == "__main__":
    sys.exit(main())
