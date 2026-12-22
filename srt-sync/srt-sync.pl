#!/usr/bin/env perl
# srt-sync: arregla subtítulos .srt desfasados.
#
# Uso:
#   perl srt-sync.pl pelicula.srt +2.5            # atrasa todo 2.5 s (aparecen después)
#   perl srt-sync.pl pelicula.srt -1.2            # adelanta todo 1.2 s
#   perl srt-sync.pl pelicula.srt -f 25:23.976    # convierte de 25 fps a 23.976 fps
#   perl srt-sync.pl pelicula.srt -s 00:01:05,300=00:01:07,000 01:40:10,000=01:40:20,500
#        -> sincroniza con dos puntos: "el subtítulo que hoy sale en A debería salir en B".
#           Corrige desfase y diferencia de velocidad a la vez.
#
# El archivo original no se toca: el resultado queda en pelicula.sync.srt
# (usa -o otro.srt para elegir el nombre).
use strict;
use warnings;
use utf8;
binmode STDOUT, ":encoding(UTF-8)";
binmode STDERR, ":encoding(UTF-8)";

sub ms_de {
    my ($t) = @_;
    $t =~ /^(\d+):(\d{1,2}):(\d{1,2})[,.](\d{1,3})$/ or die "Tiempo inválido: $t (usa HH:MM:SS,mmm)\n";
    return (($1 * 60 + $2) * 60 + $3) * 1000 + substr("${4}00", 0, 3);
}

sub texto_de {
    my ($ms) = @_;
    $ms = 0 if $ms < 0;
    return sprintf("%02d:%02d:%02d,%03d", int($ms / 3600000), int($ms / 60000) % 60, int($ms / 1000) % 60, $ms % 1000);
}

sub ayuda {
    print STDERR <<'FIN';
Uso:
  perl srt-sync.pl archivo.srt +SEGUNDOS | -SEGUNDOS
  perl srt-sync.pl archivo.srt -f FPS_ORIGEN:FPS_DESTINO
  perl srt-sync.pl archivo.srt -s ACTUAL1=CORRECTO1 ACTUAL2=CORRECTO2
Opciones:
  -o salida.srt   nombre del archivo de salida (por defecto archivo.sync.srt)
FIN
    exit 1;
}

my $entrada = shift @ARGV or ayuda();
my ($escala, $desfase) = (1, 0);
my $salida;
my $modo = shift @ARGV // ayuda();

if ($modo =~ /^[+-]?\d+(\.\d+)?$/) {
    $desfase = $modo * 1000;
} elsif ($modo eq '-f') {
    my $fps = shift @ARGV // ayuda();
    my ($de, $a) = split /:/, $fps;
    ayuda() unless $de && $a;
    $escala = $de / $a;
} elsif ($modo eq '-s') {
    my @pares = (shift @ARGV // ayuda(), shift @ARGV // ayuda());
    my @p = map { [map { ms_de($_) } split /=/] } @pares;
    die "Los dos puntos actuales no pueden ser iguales.\n" if $p[0][0] == $p[1][0];
    # Recta que pasa por los dos puntos: correcto = actual * escala + desfase
    $escala  = ($p[1][1] - $p[0][1]) / ($p[1][0] - $p[0][0]);
    $desfase = $p[0][1] - $p[0][0] * $escala;
} else {
    ayuda();
}
if (@ARGV >= 2 && $ARGV[0] eq '-o') { $salida = $ARGV[1]; }
($salida = $entrada) =~ s/(\.srt)?$/.sync.srt/i unless $salida;

open my $in, '<:raw', $entrada or die "No pude abrir $entrada: $!\n";
my $contenido = do { local $/; <$in> };
close $in;

# Detecta la codificación: muchos .srt antiguos vienen en Latin-1 / Windows-1252
my $bom = $contenido =~ s/^\xEF\xBB\xBF//;
my $es_utf8 = utf8::decode(my $prueba = $contenido);
my $cambiados = 0;

$contenido =~ s{(\d+:\d{1,2}:\d{1,2}[,.]\d{1,3})(\s*-->\s*)(\d+:\d{1,2}:\d{1,2}[,.]\d{1,3})}{
    $cambiados++;
    texto_de(int(ms_de($1) * $escala + $desfase + 0.5)) . $2 . texto_de(int(ms_de($3) * $escala + $desfase + 0.5))
}ge;

open my $out, '>:raw', $salida or die "No pude escribir $salida: $!\n";
print $out "\xEF\xBB\xBF" if $bom;
print $out $contenido;
close $out;

printf "Listo: %d subtítulos ajustados (escala %.5f, desfase %+.3f s)\n", $cambiados, $escala, $desfase / 1000;
print "Codificación detectada: ", ($es_utf8 ? "UTF-8" : "Latin-1/Windows-1252 (se mantiene igual)"), "\n";
print "Guardado en: $salida\n";
