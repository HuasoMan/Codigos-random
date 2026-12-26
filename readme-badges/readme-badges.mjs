#!/usr/bin/env node
// readme-badges: lee tu proyecto y genera los "badges" (escudos) para el README
// según lo que encuentre: lenguaje, licencia, versión, Node, Docker, tests, CI...
//
// Uso:
//   node readme-badges.mjs                  # analiza la carpeta actual
//   node readme-badges.mjs ../mi-proyecto
//   node readme-badges.mjs --insert         # los inserta en el README.md (entre marcadores)
//   node readme-badges.mjs --style for-the-badge
//
// Sin dependencias: solo Node 18+.

import { readFileSync, existsSync, writeFileSync, readdirSync } from "node:fs";
import { join, basename, resolve } from "node:path";
import { execSync } from "node:child_process";

const args = process.argv.slice(2);
const flag = (name) => args.includes(name);
const option = (name, def) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : def; };
const dir = resolve(args.find((a, i) => !a.startsWith("--") && args[i - 1] !== "--style") ?? ".");
const style = option("--style", "flat");

const file = (p) => join(dir, p);
const has = (p) => existsSync(file(p));
const read = (p) => { try { return readFileSync(file(p), "utf8"); } catch { return ""; } };
const json = (p) => { try { return JSON.parse(read(p)); } catch { return null; } };
const enc = (s) => encodeURIComponent(String(s).replace(/-/g, "--").replace(/_/g, "__"));
const badge = (label, message, color, logo, link) => {
  let url = `https://img.shields.io/badge/${enc(label)}-${enc(message)}-${color}?style=${style}`;
  if (logo) url += `&logo=${encodeURIComponent(logo)}&logoColor=white`;
  const img = `![${label}](${url})`;
  return link ? `[${img}](${link})` : img;
};

// ---------- Repositorio de GitHub (para links y badges dinámicos) ----------
let repo = null;
try {
  const remote = execSync("git remote get-url origin", { cwd: dir, stdio: ["ignore", "pipe", "ignore"] }).toString().trim();
  const m = remote.match(/github\.com[:/]([^/]+)\/(.+?)(\.git)?$/);
  if (m) repo = `${m[1]}/${m[2]}`;
} catch { /* no es un repo de git */ }

const badges = [];

// ---------- Lenguajes (según los archivos que encuentra) ----------
const LANGS = [
  ["package.json", "JavaScript", "F7DF1E", "javascript"],
  ["tsconfig.json", "TypeScript", "3178C6", "typescript"],
  ["requirements.txt", "Python", "3776AB", "python"],
  ["pyproject.toml", "Python", "3776AB", "python"],
  ["go.mod", "Go", "00ADD8", "go"],
  ["Cargo.toml", "Rust", "000000", "rust"],
  ["pom.xml", "Java", "ED8B00", "openjdk"],
  ["build.gradle", "Java", "ED8B00", "openjdk"],
  ["Gemfile", "Ruby", "CC342D", "ruby"],
  ["composer.json", "PHP", "777BB4", "php"],
  ["pubspec.yaml", "Dart", "0175C2", "dart"],
];
const seen = new Set();
for (const [f, name, color, logo] of LANGS) {
  if (has(f) && !seen.has(name)) { seen.add(name); badges.push(badge("lenguaje", name, color, logo)); }
}
if (seen.has("TypeScript")) { badges.splice(badges.findIndex((b) => b.includes("JavaScript")), 1); }

// ---------- Versión / Node / frameworks (package.json) ----------
const pkg = json("package.json");
if (pkg) {
  if (pkg.version) badges.push(badge("versión", pkg.version, "blue"));
  if (pkg.engines?.node) badges.push(badge("node", pkg.engines.node, "339933", "nodedotjs"));
  const deps = { ...pkg.dependencies, ...pkg.devDependencies };
  const FRAMEWORKS = { react: ["React", "61DAFB", "react"], vue: ["Vue", "4FC08D", "vuedotjs"], next: ["Next.js", "000000", "nextdotjs"],
    express: ["Express", "000000", "express"], svelte: ["Svelte", "FF3E00", "svelte"], vite: ["Vite", "646CFF", "vite"],
    tailwindcss: ["Tailwind", "06B6D4", "tailwindcss"], jest: ["Jest", "C21325", "jest"], vitest: ["Vitest", "6E9F18", "vitest"] };
  for (const [dep, [name, color, logo]] of Object.entries(FRAMEWORKS)) {
    if (deps?.[dep]) badges.push(badge(name, String(deps[dep]).replace(/^[\^~]/, ""), color, logo));
  }
}
const cargo = read("Cargo.toml").match(/^version\s*=\s*"([^"]+)"/m);
if (cargo) badges.push(badge("versión", cargo[1], "blue"));
const pyver = read("pyproject.toml").match(/^version\s*=\s*"([^"]+)"/m);
if (pyver) badges.push(badge("versión", pyver[1], "blue"));

// ---------- Licencia ----------
const licText = read("LICENSE") || read("LICENSE.md") || read("LICENSE.txt");
const LICENSES = [[/MIT License/i, "MIT"], [/Apache License/i, "Apache 2.0"], [/GNU GENERAL PUBLIC LICENSE[\s\S]*Version 3/i, "GPL v3"],
  [/BSD 3-Clause/i, "BSD 3"], [/Mozilla Public License/i, "MPL 2.0"], [/unlicense/i, "Unlicense"]];
const lic = pkg?.license || LICENSES.find(([re]) => re.test(licText))?.[1];
if (lic) badges.push(badge("licencia", lic, "green", null, repo ? `https://github.com/${repo}/blob/HEAD/LICENSE` : null));

// ---------- Docker, CI, tests ----------
if (has("Dockerfile") || has("docker-compose.yml") || has("compose.yaml")) badges.push(badge("docker", "listo", "2496ED", "docker"));
if (has(".github/workflows")) {
  const workflows = readdirSync(file(".github/workflows")).filter((f) => /\.ya?ml$/.test(f));
  for (const wf of workflows) {
    if (repo) badges.push(`[![${wf}](https://github.com/${repo}/actions/workflows/${wf}/badge.svg)](https://github.com/${repo}/actions/workflows/${wf})`);
  }
}
if (pkg?.scripts?.test && !/no test specified/.test(pkg.scripts.test)) badges.push(badge("tests", "npm test", "brightgreen"));

// ---------- Badges dinámicos de GitHub ----------
if (repo) {
  badges.push(`![último commit](https://img.shields.io/github/last-commit/${repo}?style=${style})`);
  badges.push(`![estrellas](https://img.shields.io/github/stars/${repo}?style=${style})`);
}

if (badges.length === 0) {
  console.error(`No encontré nada para generar badges en ${dir}.`);
  process.exit(1);
}

const block = badges.join("\n");
console.log(`\nBadges para ${repo ?? basename(dir)} (${badges.length}):\n`);
console.log(block + "\n");

if (flag("--insert")) {
  const START = "<!-- badges:start -->", END = "<!-- badges:end -->";
  let readme = read("README.md") || `# ${basename(dir)}\n`;
  const section = `${START}\n${block}\n${END}`;
  if (readme.includes(START) && readme.includes(END)) {
    readme = readme.replace(new RegExp(`${START}[\\s\\S]*?${END}`), section);
  } else {
    // Justo debajo del primer título
    readme = readme.replace(/^(# .*\n)/m, `$1\n${section}\n`);
    if (!readme.includes(START)) readme = section + "\n\n" + readme;
  }
  writeFileSync(file("README.md"), readme);
  console.log("✅ Insertados en README.md (si los vuelves a generar, se reemplazan en el mismo lugar).");
}
