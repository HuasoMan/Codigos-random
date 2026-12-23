# cuanto-necesito 📝

Script en **Python** que responde la pregunta de fin de semestre: **"¿cuánto necesito para pasar el ramo?"**. Usa la escala chilena de 1.0 a 7.0.

```bash
python cuanto_necesito.py                    # te pregunta las notas una por una
python cuanto_necesito.py ejemplo.txt        # las lee desde un archivo
python cuanto_necesito.py ramo.txt --examen 30 --eximicion 5.5
python cuanto_necesito.py ramo.txt --aprobacion 4.5   # si el ramo exige más que 4.0
```

El archivo lleva una evaluación por línea, con su ponderación y su nota. Las que todavía no das van sin nota:

```
Prueba 1, 25, 4.8
Prueba 2, 25, 3.9
Tareas,   20, 6.2
Prueba 3, 30,
```

Resultado:

```
Promedio actual (de lo que llevas): 4.9

Lo que necesitas en promedio en lo que te queda (Prueba 3 = 30%):
  • Para aprobar   (4.0): 1.9
  • Para un 5.0    (5.0): 5.3
  • Para un 6.0    (6.0): imposible (necesitarías un 8.6)

Si en lo que queda sacas...
  4.0  →  terminas con 4.6 ✅
```

- **Con examen:** con `--examen 30` te dice qué nota necesitas en el examen según la nota con que te presentes. Con `--eximicion 5.5`, también cuánto te falta para eximirte.
- Si las ponderaciones no suman 100%, te avisa y las ajusta.
- Las notas salen en verde si son 4.0 o más y en rojo si son menos.
