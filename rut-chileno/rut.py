#!/usr/bin/env python3
"""
rut.py - Validar, formatear y generar RUT chilenos.

Se puede usar como módulo:
    from rut import validar, formatear, limpiar, calcular_dv
o desde la terminal:
    python rut.py validar 12.345.678-5
    python rut.py formatear 123456785
    python rut.py dv 12345678
    python rut.py generar 5          # 5 RUT válidos al azar (para datos de prueba)
    python rut.py archivo ruts.txt   # valida un RUT por línea
"""

from __future__ import annotations

import random
import re
import sys


def limpiar(rut: str) -> str:
    """Quita puntos, guion y espacios. Deja el DV en mayúscula."""
    return re.sub(r"[^0-9kK]", "", str(rut)).upper()


def calcular_dv(cuerpo: int | str) -> str:
    """Calcula el dígito verificador con el algoritmo módulo 11."""
    total, factor = 0, 2
    for digito in reversed(str(int(cuerpo))):
        total += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - total % 11
    return {11: "0", 10: "K"}.get(resto, str(resto))


def validar(rut: str) -> bool:
    rut = limpiar(rut)
    if len(rut) < 2 or not rut[:-1].isdigit():
        return False
    return calcular_dv(rut[:-1]) == rut[-1]


def formatear(rut: str, puntos: bool = True) -> str:
    """'123456785' -> '12.345.678-5'"""
    rut = limpiar(rut)
    cuerpo, dv = rut[:-1], rut[-1]
    if puntos:
        cuerpo = f"{int(cuerpo):,}".replace(",", ".")
    return f"{cuerpo}-{dv}"


def generar(minimo: int = 5_000_000, maximo: int = 25_000_000) -> str:
    cuerpo = random.randint(minimo, maximo)
    return formatear(f"{cuerpo}{calcular_dv(cuerpo)}")


def _main(args: list[str]) -> int:
    if len(args) < 2:
        print(__doc__)
        return 1
    comando, valor = args[0], args[1]
    if comando == "validar":
        ok = validar(valor)
        print(f"{formatear(valor) if ok else valor}: {'válido ✅' if ok else 'inválido ❌'}")
        return 0 if ok else 2
    if comando == "formatear":
        print(formatear(valor))
    elif comando == "dv":
        cuerpo = limpiar(valor)
        print(formatear(cuerpo + calcular_dv(cuerpo)))
    elif comando == "generar":
        for _ in range(int(valor)):
            print(generar())
    elif comando == "archivo":
        malos = 0
        with open(valor, encoding="utf-8") as f:
            for n, linea in enumerate(f, 1):
                linea = linea.strip()
                if linea and not validar(linea):
                    malos += 1
                    print(f"Línea {n}: {linea} es inválido")
        print(f"Listo: {malos} RUT inválidos.")
    else:
        print(f"Comando desconocido: {comando}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
