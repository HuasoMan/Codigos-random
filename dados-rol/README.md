# dados-rol 🎲

Lanzador de dados para **D&D, Pathfinder y otros juegos de rol**, escrito en **TypeScript**. Usa la notación de siempre y muestra cada dado, así nadie puede decir que hiciste trampa.

```bash
bun dados.ts 1d20+5            # ataque
bun dados.ts 2d6+1d4+3         # daño con varios dados
bun dados.ts 1d20 --ventaja    # tira 2 veces y usa el mayor (--desventaja usa el menor)
bun dados.ts 4d6kh3            # 4d6 y te quedas con los 3 más altos
bun dados.ts personaje         # genera las 6 características con su modificador
bun dados.ts 1d8 -n 4          # 4 tiradas seguidas
bun dados.ts                   # modo interactivo
```

```
1d20+5  [20] + 5  =  25  ¡CRÍTICO! 🎉
4d6kh3  [2, 3, 4, 6]  =  13        (el 2 sale en gris porque se descartó)
```

| Notación | Significado |
|---|---|
| `NdM` | N dados de M caras (`d%` = d100, `dF` = dados Fudge) |
| `khX` / `klX` | Quedarse con los X más altos / más bajos |
| `dhX` / `dlX` | Descartar los X más altos / más bajos |
| `!` | Dado explosivo: si sale el máximo, se tira otro |
| `rX` | Volver a tirar una vez los resultados menores o iguales a X |

- Usa `crypto.randomInt`, así que el azar es de verdad parejo.
- Marca los 20 naturales en verde y los 1 en rojo.
- Funciona con **Bun** (`bun dados.ts`) o con **Node 22+** (`node --experimental-strip-types dados.ts`).
