# rut-chileno 🇨🇱

Validar, formatear y generar RUT chilenos en Python, sin dependencias. Sirve para formularios, para limpiar planillas o para generar datos de prueba.

```bash
python rut.py validar 12.345.678-5     # 12.345.678-5: válido ✅
python rut.py formatear 123456785      # 12.345.678-5
python rut.py dv 12345678              # calcula el dígito verificador
python rut.py generar 5                # 5 RUT válidos al azar
python rut.py archivo ruts.txt         # revisa un archivo con un RUT por línea
```

Como módulo:

```python
from rut import validar, formatear
validar("12345678-5")     # True
formatear("123456785")    # '12.345.678-5'
```

El dígito verificador se calcula con el algoritmo módulo 11 (factores 2 a 7).
