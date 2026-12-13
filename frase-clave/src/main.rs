//! frase-clave: genera contraseñas fáciles de recordar y difíciles de adivinar,
//! al estilo Diceware, con palabras en español.
//!
//! Uso:
//!   cargo run --release                 -> 1 frase de 6 palabras
//!   cargo run --release -- -p 6 -n 3    -> 3 frases de 6 palabras
//!   cargo run --release -- -s . -m      -> separador "." y le agrega un número y un símbolo

use std::env;
use std::fs::File;
use std::io::Read;
use std::process;

const PALABRAS: &str = include_str!("palabras.txt");
const SIMBOLOS: &[u8] = b"!#$%&*+-=?@";

/// Fuente de aleatoriedad segura del sistema operativo.
struct Azar {
    archivo: Option<File>,
    respaldo: u64,
}

impl Azar {
    fn nuevo() -> Self {
        let archivo = File::open("/dev/urandom").ok();
        // Respaldo para Windows: mezcla el hasher aleatorio de la librería estándar
        // con la hora. No es criptográfico, por eso se avisa más abajo.
        let respaldo = {
            use std::collections::hash_map::RandomState;
            use std::hash::{BuildHasher, Hasher};
            let mut h = RandomState::new().build_hasher();
            h.write_u128(std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos());
            h.finish()
        };
        Azar { archivo, respaldo }
    }

    fn es_seguro(&self) -> bool {
        self.archivo.is_some()
    }

    fn u64(&mut self) -> u64 {
        if let Some(f) = self.archivo.as_mut() {
            let mut buf = [0u8; 8];
            if f.read_exact(&mut buf).is_ok() {
                return u64::from_le_bytes(buf);
            }
        }
        // xorshift64*
        self.respaldo ^= self.respaldo >> 12;
        self.respaldo ^= self.respaldo << 25;
        self.respaldo ^= self.respaldo >> 27;
        self.respaldo.wrapping_mul(0x2545F4914F6CDD1D)
    }

    /// Número uniforme en [0, n) sin sesgo de módulo.
    fn bajo(&mut self, n: u64) -> u64 {
        let limite = u64::MAX - (u64::MAX % n);
        loop {
            let x = self.u64();
            if x < limite {
                return x % n;
            }
        }
    }
}

fn ayuda() -> ! {
    eprintln!("Uso: frase-clave [-p palabras] [-n cantidad] [-s separador] [-m] [-M]");
    eprintln!("  -p N   palabras por frase (default 6)");
    eprintln!("  -n N   cuántas frases generar (default 1)");
    eprintln!("  -s X   separador entre palabras (default \"-\")");
    eprintln!("  -m     agrega un número y un símbolo (para sitios que lo exigen)");
    eprintln!("  -M     primera letra de cada palabra en mayúscula");
    process::exit(1);
}

fn main() {
    let palabras: Vec<&str> = PALABRAS.lines().map(str::trim).filter(|l| !l.is_empty()).collect();
    let mut cant_palabras = 6usize;
    let mut cantidad = 1usize;
    let mut separador = String::from("-");
    let mut extras = false;
    let mut mayus = false;

    let args: Vec<String> = env::args().skip(1).collect();
    let mut i = 0;
    while i < args.len() {
        let siguiente = |i: usize| args.get(i + 1).cloned().unwrap_or_else(|| ayuda());
        match args[i].as_str() {
            "-p" => { cant_palabras = siguiente(i).parse().unwrap_or_else(|_| ayuda()); i += 1; }
            "-n" => { cantidad = siguiente(i).parse().unwrap_or_else(|_| ayuda()); i += 1; }
            "-s" => { separador = siguiente(i); i += 1; }
            "-m" => extras = true,
            "-M" => mayus = true,
            _ => ayuda(),
        }
        i += 1;
    }

    let mut azar = Azar::nuevo();
    for _ in 0..cantidad {
        let mut partes: Vec<String> = (0..cant_palabras)
            .map(|_| {
                let p = palabras[azar.bajo(palabras.len() as u64) as usize];
                if mayus {
                    let mut c = p.chars();
                    c.next().map(|f| f.to_uppercase().collect::<String>() + c.as_str()).unwrap_or_default()
                } else {
                    p.to_string()
                }
            })
            .collect();
        if extras {
            let pos = azar.bajo(partes.len() as u64) as usize;
            let numero = azar.bajo(100);
            let simbolo = SIMBOLOS[azar.bajo(SIMBOLOS.len() as u64) as usize] as char;
            partes[pos] = format!("{}{}{}", partes[pos], numero, simbolo);
        }
        println!("{}", partes.join(&separador));
    }

    let bits = (cant_palabras as f64) * (palabras.len() as f64).log2();
    eprintln!(
        "\n{} palabras posibles · ~{:.0} bits de entropía por frase{}",
        palabras.len(),
        bits,
        if bits >= 60.0 { " (muy buena)" } else if bits >= 50.0 { " (buena)" } else { " (usa más palabras para que sea más segura)" }
    );
    if !azar.es_seguro() {
        eprintln!("Aviso: no se encontró /dev/urandom; se usó una fuente de azar menos segura.");
    }
}
