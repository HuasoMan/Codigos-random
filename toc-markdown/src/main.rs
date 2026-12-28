//! toc-markdown: genera (y mantiene actualizado) el índice de un archivo Markdown,
//! con links que funcionan en GitHub, incluso con tildes y ñ.
//!
//! Uso:
//!   toc-markdown README.md                 -> muestra el índice
//!   toc-markdown README.md --insert        -> lo inserta/actualiza entre <!-- toc --> y <!-- tocstop -->
//!   toc-markdown README.md --min 2 --max 3 -> solo títulos ## y ###
//!   toc-markdown README.md --check         -> falla si el índice está desactualizado (útil en CI)

use std::collections::HashMap;
use std::env;
use std::fs;
use std::process::ExitCode;

const INICIO: &str = "<!-- toc -->";
const FIN: &str = "<!-- tocstop -->";

struct Opciones {
    archivo: String,
    insertar: bool,
    revisar: bool,
    min: usize,
    max: usize,
}

/// Convierte un título en el "slug" que usa GitHub para el ancla.
fn slug(titulo: &str) -> String {
    let limpio = quitar_markdown(titulo);
    limpio
        .to_lowercase()
        .chars()
        .filter_map(|c| {
            if c.is_alphanumeric() || c == '_' || c == '-' {
                Some(c)
            } else if c == ' ' {
                Some('-')
            } else {
                None
            }
        })
        .collect()
}

/// Quita links, código y énfasis del título: [texto](url) -> texto, `x` -> x
fn quitar_markdown(texto: &str) -> String {
    let mut salida = String::new();
    let chars: Vec<char> = texto.chars().collect();
    let mut i = 0;
    while i < chars.len() {
        match chars[i] {
            '[' => {
                // [texto](url): nos quedamos con texto
                if let Some(cierre) = chars[i..].iter().position(|&c| c == ']') {
                    let texto_link: String = chars[i + 1..i + cierre].iter().collect();
                    salida.push_str(&texto_link);
                    i += cierre + 1;
                    if i < chars.len() && chars[i] == '(' {
                        if let Some(p) = chars[i..].iter().position(|&c| c == ')') {
                            i += p + 1;
                        }
                    }
                    continue;
                }
                salida.push('[');
            }
            '*' | '`' => {}
            c => salida.push(c),
        }
        i += 1;
    }
    salida.trim().to_string()
}

fn generar(contenido: &str, min: usize, max: usize) -> String {
    let mut vistos: HashMap<String, usize> = HashMap::new();
    let mut en_codigo = false;
    let mut dentro_toc = false;
    let mut lineas = Vec::new();

    for linea in contenido.lines() {
        let t = linea.trim_start();
        if t.starts_with("```") || t.starts_with("~~~") {
            en_codigo = !en_codigo;
            continue;
        }
        if t == INICIO { dentro_toc = true; continue; }
        if t == FIN { dentro_toc = false; continue; }
        if en_codigo || dentro_toc || !t.starts_with('#') {
            continue;
        }
        let nivel = t.chars().take_while(|&c| c == '#').count();
        if nivel > 6 || !t[nivel..].starts_with(' ') {
            continue;
        }
        let titulo = t[nivel..].trim().trim_end_matches('#').trim();
        let base = slug(titulo);
        // GitHub agrega -1, -2... cuando hay títulos repetidos
        let n = vistos.entry(base.clone()).or_insert(0);
        let ancla = if *n == 0 { base.clone() } else { format!("{}-{}", base, n) };
        *n += 1;

        if nivel < min || nivel > max {
            continue;
        }
        let sangria = "  ".repeat(nivel - min);
        lineas.push(format!("{}- [{}](#{})", sangria, quitar_markdown(titulo), ancla));
    }
    lineas.join("\n")
}

fn leer_opciones() -> Result<Opciones, String> {
    let mut o = Opciones { archivo: String::new(), insertar: false, revisar: false, min: 2, max: 4 };
    let args: Vec<String> = env::args().skip(1).collect();
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--insert" => o.insertar = true,
            "--check" => o.revisar = true,
            "--min" | "--max" => {
                let v: usize = args.get(i + 1).and_then(|v| v.parse().ok()).ok_or("falta el número")?;
                if args[i] == "--min" { o.min = v } else { o.max = v }
                i += 1;
            }
            "-h" | "--help" => return Err(String::new()),
            a if a.starts_with('-') => return Err(format!("opción desconocida: {}", a)),
            a => o.archivo = a.to_string(),
        }
        i += 1;
    }
    if o.archivo.is_empty() {
        return Err("falta el archivo .md".into());
    }
    Ok(o)
}

fn main() -> ExitCode {
    let o = match leer_opciones() {
        Ok(o) => o,
        Err(e) => {
            if !e.is_empty() { eprintln!("Error: {}", e); }
            eprintln!("Uso: toc-markdown ARCHIVO.md [--insert] [--check] [--min N] [--max N]");
            return ExitCode::from(1);
        }
    };
    let contenido = match fs::read_to_string(&o.archivo) {
        Ok(c) => c,
        Err(e) => { eprintln!("No pude leer {}: {}", o.archivo, e); return ExitCode::from(1); }
    };
    let indice = generar(&contenido, o.min, o.max);
    let bloque = format!("{}\n{}\n{}", INICIO, indice, FIN);

    let nuevo = match (contenido.find(INICIO), contenido.find(FIN)) {
        (Some(a), Some(b)) if b > a => format!("{}{}{}", &contenido[..a], bloque, &contenido[b + FIN.len()..]),
        _ => {
            // Si no hay marcadores, se pone después del primer título
            let mut partes = contenido.splitn(2, '\n');
            let primera = partes.next().unwrap_or("");
            let resto = partes.next().unwrap_or("");
            if primera.starts_with("# ") {
                format!("{}\n\n{}\n\n{}", primera, bloque, resto.trim_start_matches('\n'))
            } else {
                format!("{}\n\n{}", bloque, contenido)
            }
        }
    };

    if o.revisar {
        if nuevo == contenido {
            println!("✅ El índice de {} está al día.", o.archivo);
            return ExitCode::SUCCESS;
        }
        eprintln!("❌ El índice de {} está desactualizado. Ejecuta: toc-markdown {} --insert", o.archivo, o.archivo);
        return ExitCode::from(2);
    }
    if o.insertar {
        if let Err(e) = fs::write(&o.archivo, &nuevo) {
            eprintln!("No pude escribir {}: {}", o.archivo, e);
            return ExitCode::from(1);
        }
        println!("✅ Índice actualizado en {} ({} títulos).", o.archivo, indice.lines().count());
    } else {
        println!("{}", indice);
    }
    ExitCode::SUCCESS
}
