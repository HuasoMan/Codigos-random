#!/usr/bin/env bun
/**
 * dados-rol: lanzador de dados para D&D, Pathfinder y otros juegos de rol,
 * usando la notación de siempre.
 *
 * Uso:
 *   bun dados.ts 1d20+5              ->  ataque con +5
 *   bun dados.ts 2d6+1d4+3           ->  daño con varios dados
 *   bun dados.ts 4d6kh3              ->  4d6 y te quedas con los 3 más altos (crear personaje)
 *   bun dados.ts 1d20 --ventaja      ->  tira 2 veces y usa el mayor (--desventaja: el menor)
 *   bun dados.ts 3d6! -n 5           ->  dados que explotan, 5 veces
 *   bun dados.ts personaje           ->  genera las 6 características (4d6kh3)
 *   bun dados.ts                     ->  modo interactivo
 *
 * También funciona con Node 22+:  node --experimental-strip-types dados.ts 1d20
 *
 * Notación soportada:
 *   NdM      N dados de M caras (d% = d100, dF = dados Fudge -1/0/+1)
 *   khX/klX  quedarse con los X más altos / más bajos
 *   dhX/dlX  descartar los X más altos / más bajos
 *   !        dado explosivo (si sale el máximo, se tira otro)
 *   rX       volver a tirar los resultados <= X (una vez)
 */

import { randomInt } from "node:crypto";
import { createInterface } from "node:readline";

type Grupo = {
  texto: string;
  signo: 1 | -1;
  tiradas: number[];
  usadas: boolean[];
  total: number;
};

const COLORES = { gris: "\x1b[90m", verde: "\x1b[32m", rojo: "\x1b[31m", amarillo: "\x1b[33m", negrita: "\x1b[1m", fin: "\x1b[0m" };
// Sin colores si la salida no es una terminal (por ejemplo, si la mandas a un archivo)
const C: typeof COLORES = process.stdout.isTTY
  ? COLORES
  : (Object.fromEntries(Object.keys(COLORES).map((k) => [k, ""])) as typeof COLORES);

function dado(caras: number | "F"): number {
  if (caras === "F") return randomInt(0, 3) - 1;
  return randomInt(1, caras + 1);
}

function tirarGrupo(texto: string, signo: 1 | -1): Grupo {
  const m = texto.match(/^(\d*)d(\d+|%|F)(!)?(?:r(\d+))?(?:(kh|kl|dh|dl)(\d+))?$/i);
  if (!m) {
    const n = Number(texto);
    if (Number.isNaN(n)) throw new Error(`No entiendo "${texto}"`);
    return { texto, signo, tiradas: [n], usadas: [true], total: n * signo };
  }
  const cantidad = Number(m[1] || 1);
  const caras: number | "F" = m[2] === "%" ? 100 : m[2].toUpperCase() === "F" ? "F" : Number(m[2]);
  if (cantidad > 1000 || cantidad < 1) throw new Error("Usa entre 1 y 1000 dados");
  if (caras !== "F" && caras < 2) throw new Error("Un dado necesita al menos 2 caras");
  const explota = Boolean(m[3]) && caras !== "F";
  const reroll = m[4] ? Number(m[4]) : null;

  const tiradas: number[] = [];
  for (let i = 0; i < cantidad; i++) {
    let v = dado(caras);
    if (reroll !== null && v <= reroll) v = dado(caras);
    tiradas.push(v);
    let extra = 0;
    while (explota && v === caras && extra++ < 50) {
      v = dado(caras);
      tiradas.push(v);
    }
  }

  const usadas = tiradas.map(() => true);
  if (m[5]) {
    const x = Math.min(Number(m[6]), tiradas.length);
    const orden = tiradas.map((v, i) => [v, i]).sort((a, b) => a[0] - b[0]).map(([, i]) => i);
    const tipo = m[5].toLowerCase();
    // Índices que se descartan
    const descartar =
      tipo === "kh" ? orden.slice(0, tiradas.length - x) :
      tipo === "kl" ? orden.slice(x) :
      tipo === "dh" ? orden.slice(tiradas.length - x) :
      orden.slice(0, x);
    descartar.forEach((i) => (usadas[i] = false));
  }
  const total = tiradas.reduce((s, v, i) => s + (usadas[i] ? v : 0), 0) * signo;
  return { texto, signo, tiradas, usadas, total };
}

function tirar(expresion: string) {
  const limpia = expresion.replace(/\s+/g, "");
  if (!limpia) throw new Error("Expresión vacía");
  const partes = limpia.match(/[+-]?[^+-]+/g) ?? [];
  const grupos = partes.map((p) => tirarGrupo(p.replace(/^[+-]/, ""), p.startsWith("-") ? -1 : 1));
  return { grupos, total: grupos.reduce((s, g) => s + g.total, 0) };
}

function mostrar(expresion: string, r: ReturnType<typeof tirar>) {
  const c = C;
  const detalle = r.grupos.map((g, i) => {
    const signo = i === 0 ? (g.signo < 0 ? "-" : "") : g.signo < 0 ? " - " : " + ";
    if (!/d/i.test(g.texto)) return signo + g.texto;
    const caras = g.texto.match(/d(\d+|%)/i)?.[1];
    const max = caras === "%" ? 100 : Number(caras);
    const nums = g.tiradas.map((v, j) => {
      if (!g.usadas[j]) return `${c.gris}${v}${c.fin}`;
      if (v === max && /^1?d20/i.test(g.texto)) return `${c.verde}${c.negrita}${v}${c.fin}`;
      if (v === 1 && /^1?d20/i.test(g.texto)) return `${c.rojo}${c.negrita}${v}${c.fin}`;
      return String(v);
    });
    return `${signo}[${nums.join(", ")}]`;
  }).join("");

  let nota = "";
  const d20 = r.grupos.find((g) => /^1?d20$/i.test(g.texto));
  if (d20?.tiradas.length === 1 && d20.tiradas[0] === 20) nota = `  ${c.verde}¡CRÍTICO! 🎉${c.fin}`;
  if (d20?.tiradas.length === 1 && d20.tiradas[0] === 1) nota = `  ${c.rojo}Pifia 💀${c.fin}`;
  console.log(`${c.amarillo}${expresion}${c.fin}  ${detalle}  =  ${c.negrita}${r.total}${c.fin}${nota}`);
}

function ventaja(expresion: string, modo: "ventaja" | "desventaja") {
  const a = tirar(expresion), b = tirar(expresion);
  const elegida = (modo === "ventaja" ? a.total >= b.total : a.total <= b.total) ? a : b;
  console.log(`${C.gris}Tiradas: ${a.total} y ${b.total} (${modo})${C.fin}`);
  mostrar(expresion, elegida);
}

function personaje() {
  const nombres = ["Fuerza", "Destreza", "Constitución", "Inteligencia", "Sabiduría", "Carisma"];
  let suma = 0;
  console.log(`${C.negrita}Características (4d6, se descarta el más bajo)${C.fin}`);
  for (const n of nombres) {
    const r = tirar("4d6kh3");
    suma += r.total;
    const mod = Math.floor((r.total - 10) / 2);
    process.stdout.write(`  ${n.padEnd(13)}`);
    const g = r.grupos[0];
    const dados = g.tiradas.map((v, i) => (g.usadas[i] ? String(v) : `${C.gris}${v}${C.fin}`)).join(", ");
    console.log(`${String(r.total).padStart(2)}  (${mod >= 0 ? "+" : ""}${mod})   ${C.gris}[${C.fin}${dados}${C.gris}]${C.fin}`);
  }
  console.log(`  ${"Total".padEnd(13)}${suma}${suma < 70 ? `  ${C.gris}(bajito... ¿tu DM te deja volver a tirar?)${C.fin}` : ""}`);
}

function ejecutar(args: string[]) {
  const n = args.includes("-n") ? Number(args[args.indexOf("-n") + 1]) : 1;
  const modo = args.includes("--ventaja") ? "ventaja" : args.includes("--desventaja") ? "desventaja" : null;
  const expr = args.filter((a, i) => !a.startsWith("-") && args[i - 1] !== "-n").join("");
  if (expr === "personaje") return personaje();
  for (let i = 0; i < Math.max(1, n); i++) {
    modo ? ventaja(expr, modo) : mostrar(expr, tirar(expr));
  }
}

const args = process.argv.slice(2);
if (args.length === 0) {
  console.log(`${C.negrita}🎲 Dados de rol${C.fin} — escribe una tirada (ej: 1d20+5, 4d6kh3, 2d6+1d4, personaje). Enter vacío para salir.`);
  const rl = createInterface({ input: process.stdin, output: process.stdout, prompt: "🎲 > " });
  rl.prompt();
  rl.on("line", (linea) => {
    if (!linea.trim()) return rl.close();
    try { ejecutar(linea.trim().split(/\s+/)); } catch (e) { console.log(`${C.rojo}${(e as Error).message}${C.fin}`); }
    rl.prompt();
  });
} else {
  try { ejecutar(args); } catch (e) { console.error((e as Error).message); process.exit(1); }
}
