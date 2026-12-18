# escalar-receta 🍳

Programa en **Java** que ajusta una receta a otra cantidad de porciones. Si la receta es para 8 y van a ser 12, te dice cuánto de cada cosa, en fracciones de cocina (`3 3/4 tazas`) y no en decimales raros (`3.75`).

```bash
java EscalarReceta.java queque.txt 8 12              # de 8 porciones a 12
java EscalarReceta.java queque.txt 8 4 --metrico     # a 4 porciones, en gramos y ml
```

Con Java 11 o más nuevo no hay que compilar nada aparte.

```
🍳 Receta para 12 porciones (x1.50)

  3 3/4 tazas de harina
  1 1/2 taza de azúcar
  4 1/2 huevos
  3/4 taza de leche
  300 g de chips de chocolate
```

**La receta** es un archivo de texto con un ingrediente por línea que empieza por la cantidad. Acepta `2`, `2,5`, `1/2`, `2 1/2` y `½`. Hay un ejemplo en `queque.txt`.

- Reconoce tazas, cucharadas (`cda`), cucharaditas (`cdta`), ml, litros, gramos y kilos.
- Con `--metrico` pasa tazas y cucharadas a **gramos** para ingredientes comunes (harina, azúcar, mantequilla, cacao...) y a **ml** para los líquidos. Son equivalencias aproximadas.
- Lo que se cuenta por unidad (huevos) se redondea a la media unidad y te muestra el valor exacto si cambió.
- Las líneas sin cantidad ("Sal a gusto") quedan igual.
