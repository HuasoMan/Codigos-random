// sudoku-solver: resuelve cualquier sudoku en milisegundos y te da pistas
// si solo quieres ayuda para avanzar (sin que te lo resuelva entero).
//
// Compilar:  g++ -O2 -std=c++17 -o sudoku sudoku.cpp
// Uso:
//   ./sudoku ejemplo.txt                 // resuelve el sudoku del archivo
//   ./sudoku "53..7....6..195...."       // también acepta las 81 casillas en una línea
//   ./sudoku ejemplo.txt --pista         // solo te dice UNA casilla segura y por qué
//   ./sudoku ejemplo.txt --contar        // revisa si la solución es única
//
// En el archivo, las casillas vacías pueden ser '.', '0' o '_'. Se ignoran
// espacios, saltos de línea y los separadores | - +.
//
// Algoritmo: backtracking con máscaras de bits, eligiendo siempre la casilla
// con menos opciones (heurística MRV). Resuelve incluso los "más difíciles del mundo".
#include <array>
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <unistd.h>

using namespace std;

struct Sudoku {
    array<int, 81> celda{};
    array<int, 9> fila{}, col{}, caja{};  // bits 1..9 de los números usados

    static int nCaja(int i) { return (i / 27) * 3 + (i % 9) / 3; }

    bool poner(int i, int v) {
        int b = 1 << v;
        if ((fila[i / 9] | col[i % 9] | caja[nCaja(i)]) & b) return false;
        celda[i] = v;
        fila[i / 9] |= b; col[i % 9] |= b; caja[nCaja(i)] |= b;
        return true;
    }
    void quitar(int i) {
        int b = ~(1 << celda[i]);
        fila[i / 9] &= b; col[i % 9] &= b; caja[nCaja(i)] &= b;
        celda[i] = 0;
    }
    int opciones(int i) const { return ~(fila[i / 9] | col[i % 9] | caja[nCaja(i)]) & 0x3FE; }

    array<int, 81> solucion{};
    bool haySolucion = false;

    // Cuenta soluciones (se detiene al llegar a `limite`) y guarda la primera en `solucion`
    long buscar(long limite, long &nodos) {
        nodos++;
        int mejor = -1, mejorCant = 10;
        for (int i = 0; i < 81; i++) {
            if (celda[i]) continue;
            int c = __builtin_popcount(opciones(i));
            if (c < mejorCant) { mejor = i; mejorCant = c; if (c <= 1) break; }
        }
        if (mejor == -1) {  // tablero completo
            if (!haySolucion) { solucion = celda; haySolucion = true; }
            return 1;
        }
        if (mejorCant == 0) return 0;  // sin salida: hay que retroceder
        long total = 0;
        int ops = opciones(mejor);
        for (int v = 1; v <= 9 && total < limite; v++) {
            if (!(ops & (1 << v))) continue;
            poner(mejor, v);
            total += buscar(limite - total, nodos);
            quitar(mejor);
        }
        return total;
    }

    long resolver(long limite, long &nodos) {
        long n = buscar(limite, nodos);
        if (haySolucion) celda = solucion;
        return n;
    }
};

static string leerEntrada(const string &arg) {
    ifstream f(arg);
    string texto;
    if (f) { stringstream ss; ss << f.rdbuf(); texto = ss.str(); }
    else texto = arg;
    string limpio;
    for (char c : texto) {
        if (c >= '1' && c <= '9') limpio += c;
        else if (c == '.' || c == '0' || c == '_') limpio += '.';
    }
    return limpio;
}

static void imprimir(const Sudoku &s, const array<int, 81> &original) {
    for (int r = 0; r < 9; r++) {
        if (r && r % 3 == 0) cout << "  ------+-------+------\n";
        cout << "  ";
        for (int c = 0; c < 9; c++) {
            if (c && c % 3 == 0) cout << "| ";
            int i = r * 9 + c;
            if (!s.celda[i]) cout << ". ";
            else if (original[i]) cout << s.celda[i] << ' ';
            else if (isatty(STDOUT_FILENO)) cout << "\033[36m" << s.celda[i] << "\033[0m ";  // los números nuevos en color
            else cout << s.celda[i] << ' ';
        }
        cout << '\n';
    }
}

// Busca una casilla que se pueda deducir sin adivinar y explica por qué
static bool pista(const Sudoku &s) {
    const char *nombres[] = {"fila", "columna", "caja"};
    // 1) Única opción posible en una casilla ("naked single")
    for (int i = 0; i < 81; i++) {
        if (s.celda[i]) continue;
        int ops = s.opciones(i);
        if (__builtin_popcount(ops) == 1) {
            cout << "💡 Fila " << i / 9 + 1 << ", columna " << i % 9 + 1 << ": solo puede ir un "
                 << __builtin_ctz(ops) << " (los demás números ya están en su fila, columna o caja).\n";
            return true;
        }
    }
    // 2) Un número que solo cabe en un lugar de una fila/columna/caja ("hidden single")
    for (int tipo = 0; tipo < 3; tipo++)
        for (int u = 0; u < 9; u++)
            for (int v = 1; v <= 9; v++) {
                int donde = -1, cuantos = 0;
                for (int k = 0; k < 9; k++) {
                    int i = tipo == 0 ? u * 9 + k : tipo == 1 ? k * 9 + u : (u / 3) * 27 + (u % 3) * 3 + (k / 3) * 9 + k % 3;
                    if (!s.celda[i] && (s.opciones(i) & (1 << v))) { donde = i; cuantos++; }
                }
                if (cuantos == 1) {
                    cout << "💡 En la " << nombres[tipo] << ' ' << u + 1 << " el " << v << " solo cabe en fila "
                         << donde / 9 + 1 << ", columna " << donde % 9 + 1 << ".\n";
                    return true;
                }
            }
    cout << "Este sudoku necesita técnicas más avanzadas para seguir. Prueba sin --pista para ver la solución.\n";
    return false;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        cerr << "Uso: ./sudoku ARCHIVO_O_81_CASILLAS [--pista] [--contar]\n";
        return 1;
    }
    bool modoPista = false, contar = false;
    for (int i = 2; i < argc; i++) {
        string a = argv[i];
        if (a == "--pista") modoPista = true;
        else if (a == "--contar") contar = true;
    }

    string datos = leerEntrada(argv[1]);
    if (datos.size() != 81) {
        cerr << "Encontré " << datos.size() << " casillas y un sudoku tiene 81. Revisa el archivo.\n";
        return 1;
    }
    Sudoku s;
    for (int i = 0; i < 81; i++) {
        if (datos[i] == '.') continue;
        if (!s.poner(i, datos[i] - '0')) {
            cerr << "El sudoku tiene un error: el " << datos[i] << " de la fila " << i / 9 + 1 << ", columna "
                 << i % 9 + 1 << " ya está repetido.\n";
            return 1;
        }
    }
    array<int, 81> original = s.celda;
    int pistas = 0;
    for (int v : original) pistas += v != 0;

    if (modoPista) { imprimir(s, original); cout << '\n'; return pista(s) ? 0 : 2; }

    long nodos = 0;
    auto t0 = chrono::steady_clock::now();
    long soluciones = s.resolver(contar ? 2 : 1, nodos);
    double ms = chrono::duration<double, milli>(chrono::steady_clock::now() - t0).count();

    if (!soluciones) { cout << "Este sudoku no tiene solución 😵\n"; return 2; }
    cout << "\n";
    imprimir(s, original);
    cout << "\n  Resuelto en " << ms << " ms · " << nodos << " pasos · " << pistas << " números iniciales\n";
    if (contar) cout << (soluciones == 1 ? "  ✅ La solución es única.\n" : "  ⚠ Tiene más de una solución (el sudoku está mal hecho).\n");
    return 0;
}
