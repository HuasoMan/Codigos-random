# sudoku-solver 🧩

Programa en **C++** que resuelve cualquier sudoku en milisegundos, incluso el llamado "sudoku más difícil del mundo" (el de `ejemplo.txt`). Y si no quieres que te lo resuelva entero, te da **una pista** explicando por qué va ese número.

```bash
g++ -O2 -std=c++17 -o sudoku sudoku.cpp

./sudoku ejemplo.txt                  # resuelve el sudoku
./sudoku ejemplo.txt --pista          # solo una pista, con la explicación
./sudoku ejemplo.txt --contar         # revisa que la solución sea única
./sudoku "53..7....6..195....98....6.8...6...34..8.3..17...2...6.6....28....419..5....8..79"
```

```
💡 Fila 5, columna 5: solo puede ir un 5 (los demás números ya están en su fila, columna o caja).
```

**Formato:** el sudoku se escribe en un archivo con las casillas vacías como `.`, `0` o `_`. Los espacios y separadores (`|`, `-`, `+`) se ignoran, así que puedes escribirlo como se vea más claro. También puedes pasar las 81 casillas en una sola línea.

- Los números que encontró el programa salen en color, para distinguirlos de los originales.
- Avisa si el sudoku tiene un número repetido o si no tiene solución.
- **Cómo funciona:** usa backtracking con máscaras de bits y siempre prueba primero la casilla con menos opciones posibles (heurística MRV). Eso reduce muchísimo la búsqueda.
