import java.io.IOException;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * EscalarReceta: ajusta las cantidades de una receta a otra cantidad de porciones
 * y convierte medidas caseras (tazas, cucharadas) a gramos/ml si se pide.
 *
 * Uso (Java 11 o superior, sin compilar aparte):
 *   java EscalarReceta.java receta.txt 4 10          // receta para 4 -> para 10
 *   java EscalarReceta.java receta.txt 4 10 --metrico
 *
 * Formato de la receta: un ingrediente por línea, empezando por la cantidad.
 *   2 1/2 tazas de harina
 *   3 huevos
 *   1/2 cdta de sal
 *   200 g de mantequilla
 *   Sal a gusto                 (las líneas sin número se copian tal cual)
 */
public class EscalarReceta {

    // Cantidad al inicio: "2", "2.5", "2,5", "1/2", "2 1/2", "½"
    private static final Pattern CANTIDAD = Pattern.compile(
            "^\\s*(\\d+\\s+\\d+/\\d+|\\d+/\\d+|\\d+(?:[.,]\\d+)?|[½⅓⅔¼¾⅛])\\s*(.*)$");

    private record Unidad(String[] nombres, double ml, String tipo) {}

    // Equivalencias aproximadas en ml (medidas usadas en Latinoamérica)
    private static final Unidad[] UNIDADES = {
            new Unidad(new String[]{"tazas", "taza"}, 240, "vol"),
            new Unidad(new String[]{"cucharadas", "cucharada", "cdas", "cda"}, 15, "vol"),
            new Unidad(new String[]{"cucharaditas", "cucharadita", "cdtas", "cdta"}, 5, "vol"),
            new Unidad(new String[]{"ml"}, 1, "vol"),
            new Unidad(new String[]{"litros", "litro", "l"}, 1000, "vol"),
            new Unidad(new String[]{"g", "gr", "gramos", "gramo"}, 1, "peso"),
            new Unidad(new String[]{"kg", "kilos", "kilo"}, 1000, "peso"),
    };

    // Densidad aproximada (gramos por ml) de ingredientes comunes, para pasar tazas a gramos
    private static final Object[][] DENSIDADES = {
            {"harina", 0.53}, {"azúcar flor", 0.5}, {"azucar flor", 0.5}, {"azúcar", 0.85}, {"azucar", 0.85},
            {"mantequilla", 0.95}, {"arroz", 0.85}, {"avena", 0.38}, {"cacao", 0.42},
            {"leche", 1.03}, {"agua", 1.0}, {"aceite", 0.92}, {"miel", 1.42}, {"sal", 1.2},
    };

    public static void main(String[] args) throws IOException {
        System.setOut(new PrintStream(System.out, true, StandardCharsets.UTF_8));
        if (args.length < 3) {
            System.err.println("Uso: java EscalarReceta.java receta.txt PORCIONES_ORIGINALES PORCIONES_NUEVAS [--metrico]");
            System.exit(1);
        }
        List<String> lineas = Files.readAllLines(Path.of(args[0]), StandardCharsets.UTF_8);
        double origen = Double.parseDouble(args[1].replace(',', '.'));
        double destino = Double.parseDouble(args[2].replace(',', '.'));
        boolean metrico = args.length > 3 && args[3].equals("--metrico");
        double factor = destino / origen;

        System.out.printf(Locale.ROOT, "%n🍳 Receta para %s porciones (x%.2f)%n%n", fmtNum(destino), factor);
        for (String linea : lineas) {
            System.out.println(convertir(linea, factor, metrico));
        }
        System.out.println();
    }

    static String convertir(String linea, double factor, boolean metrico) {
        Matcher m = CANTIDAD.matcher(linea);
        if (linea.isBlank() || !m.matches()) return "  " + linea;

        double cantidad = parsear(m.group(1)) * factor;
        String resto = m.group(2);
        String[] palabras = resto.split("\\s+", 2);
        Unidad unidad = buscarUnidad(palabras[0]);

        if (unidad == null) {
            // Cosas que se cuentan (huevos, dientes de ajo): se redondean a la media unidad
            double redondeado = Math.max(0.5, Math.round(cantidad * 2) / 2.0);
            String aviso = Math.abs(redondeado - cantidad) > 0.05
                    ? String.format(Locale.ROOT, "   (exacto: %.2f)", cantidad) : "";
            return "  " + fraccion(redondeado) + " " + resto + aviso;
        }

        String ingrediente = palabras.length > 1 ? palabras[1] : "";
        if (metrico && unidad.tipo().equals("vol") && unidad.ml() > 1) {
            double ml = cantidad * unidad.ml();
            Double densidad = densidad(ingrediente);
            if (densidad != null && !esLiquido(ingrediente)) {
                return String.format(Locale.ROOT, "  %s g %s", fmtNum(Math.round(ml * densidad)), ingrediente);
            }
            return String.format(Locale.ROOT, "  %s ml %s", fmtNum(Math.round(ml)), ingrediente);
        }
        if (unidad.tipo().equals("peso") || unidad.ml() == 1 || unidad.ml() == 1000) {
            return "  " + fmtNum(Math.round(cantidad * 10) / 10.0) + " " + resto;
        }
        return "  " + fraccion(cantidad) + " " + resto;
    }

    static double parsear(String s) {
        switch (s) {
            case "½": return 0.5;
            case "⅓": return 1 / 3.0;
            case "⅔": return 2 / 3.0;
            case "¼": return 0.25;
            case "¾": return 0.75;
            case "⅛": return 0.125;
        }
        s = s.trim().replace(',', '.');
        if (s.contains(" ")) {
            String[] p = s.split("\\s+");
            return Double.parseDouble(p[0]) + parsear(p[1]);
        }
        if (s.contains("/")) {
            String[] p = s.split("/");
            return Double.parseDouble(p[0]) / Double.parseDouble(p[1]);
        }
        return Double.parseDouble(s);
    }

    /** Muestra la cantidad como fracción de cocina: 1 1/2, 3/4, 2 1/3... */
    static String fraccion(double x) {
        int entero = (int) Math.floor(x + 1e-9);
        double resto = x - entero;
        String[] nombres = {"", "1/8", "1/4", "1/3", "1/2", "2/3", "3/4", ""};
        double[] valores = {0, 0.125, 0.25, 1 / 3.0, 0.5, 2 / 3.0, 0.75, 1};
        int mejor = 0;
        for (int i = 1; i < valores.length; i++) {
            if (Math.abs(resto - valores[i]) < Math.abs(resto - valores[mejor])) mejor = i;
        }
        if (mejor == valores.length - 1) { entero++; mejor = 0; }
        if (entero == 0 && mejor == 0) return fmtNum(Math.round(x * 100) / 100.0);
        if (mejor == 0) return String.valueOf(entero);
        return entero == 0 ? nombres[mejor] : entero + " " + nombres[mejor];
    }

    static Unidad buscarUnidad(String palabra) {
        String p = palabra.toLowerCase(Locale.ROOT).replace(".", "");
        for (Unidad u : UNIDADES) for (String n : u.nombres()) if (n.equals(p)) return u;
        return null;
    }

    static Double densidad(String ingrediente) {
        String texto = ingrediente.toLowerCase(Locale.ROOT);
        for (Object[] d : DENSIDADES) if (texto.contains((String) d[0])) return (Double) d[1];
        return null;
    }

    static boolean esLiquido(String ingrediente) {
        String t = ingrediente.toLowerCase(Locale.ROOT);
        return t.contains("leche") || t.contains("agua") || t.contains("aceite") || t.contains("jugo");
    }

    static String fmtNum(double x) {
        return x == Math.rint(x) ? String.valueOf((long) x) : String.format(Locale.ROOT, "%.1f", x);
    }
}
