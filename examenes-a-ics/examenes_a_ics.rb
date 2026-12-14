#!/usr/bin/env ruby
# frozen_string_literal: true

# examenes-a-ics: convierte un CSV con tus pruebas, entregas y controles
# en un archivo .ics que puedes importar a Google Calendar, Outlook o el
# calendario del celular, con recordatorios automáticos.
#
# Uso:
#   ruby examenes_a_ics.rb fechas.csv                # genera fechas.ics
#   ruby examenes_a_ics.rb fechas.csv -o semestre.ics
#   ruby examenes_a_ics.rb fechas.csv --avisos 7,2,1 # avisos 7, 2 y 1 días antes
#
# Formato del CSV (la primera fila son los títulos):
#   ramo,tipo,fecha,hora,lugar,nota
#   INF-522,Prueba 2,2026-12-15,10:00,Sala 204,Entra todo
#   INF-525,Entrega,15-12-2026,23:59,,Subir a la plataforma
#
# - "fecha" acepta AAAA-MM-DD o DD-MM-AAAA (o con /).
# - Si "hora" está vacía, se crea como evento de día completo.
# - "lugar" y "nota" son opcionales.

require "csv"
require "date"
require "digest"
require "optparse"

opciones = { avisos: [3, 1], duracion: 90, zona: "America/Santiago" }
OptionParser.new do |o|
  o.banner = "Uso: ruby examenes_a_ics.rb archivo.csv [opciones]"
  o.on("-o", "--salida ARCHIVO", "Nombre del .ics de salida") { |v| opciones[:salida] = v }
  o.on("--avisos DIAS", "Días de anticipación de los avisos, separados por coma (default 3,1)") do |v|
    opciones[:avisos] = v.split(",").map(&:to_i)
  end
  o.on("--duracion MIN", Integer, "Duración en minutos de los eventos con hora (default 90)") { |v| opciones[:duracion] = v }
  o.on("--zona ZONA", "Zona horaria (default America/Santiago)") { |v| opciones[:zona] = v }
end.parse!

entrada = ARGV.first or abort("Falta el archivo CSV. Usa -h para ver la ayuda.")
salida = opciones[:salida] || entrada.sub(/\.csv\z/i, "") + ".ics"

def leer_fecha(texto)
  texto = texto.to_s.strip.tr("/", "-")
  case texto
  when /\A\d{4}-\d{1,2}-\d{1,2}\z/ then Date.strptime(texto, "%Y-%m-%d")
  when /\A\d{1,2}-\d{1,2}-\d{4}\z/ then Date.strptime(texto, "%d-%m-%Y")
  else raise ArgumentError, "fecha inválida: '#{texto}'"
  end
end

# Escapa texto según el formato iCalendar (RFC 5545)
def ical(texto)
  texto.to_s.gsub(/[\\;,]/) { |c| "\\#{c}" }.gsub(/\r?\n/, "\\n")
end

# Las líneas de un .ics no deben pasar de 75 bytes
def plegar(linea)
  partes = []
  actual = +""
  linea.each_char do |c|
    if (actual + c).bytesize > 74
      partes << actual
      actual = +" "
    end
    actual << c
  end
  (partes << actual).join("\r\n")
end

eventos = []
errores = 0
CSV.foreach(entrada, headers: true, header_converters: ->(h) { h.to_s.strip.downcase }, encoding: "bom|utf-8")
   .with_index(2) do |fila, n|
  begin
    fecha = leer_fecha(fila["fecha"])
    hora = fila["hora"].to_s.strip
    titulo = [fila["tipo"], fila["ramo"]].map { |x| x.to_s.strip }.reject(&:empty?).join(" · ")
    titulo = "Evento" if titulo.empty?
    uid = Digest::SHA1.hexdigest("#{fila['ramo']}|#{fila['tipo']}|#{fecha}") + "@examenes-a-ics"

    lineas = ["BEGIN:VEVENT", "UID:#{uid}",
              "DTSTAMP:#{Time.now.utc.strftime('%Y%m%dT%H%M%SZ')}",
              "SUMMARY:📚 #{ical(titulo)}"]
    if hora.empty?
      lineas << "DTSTART;VALUE=DATE:#{fecha.strftime('%Y%m%d')}"
      lineas << "DTEND;VALUE=DATE:#{(fecha + 1).strftime('%Y%m%d')}"
    else
      h, m = hora.split(":").map(&:to_i)
      inicio = DateTime.new(fecha.year, fecha.month, fecha.day, h, m || 0)
      fin = inicio + Rational(opciones[:duracion], 24 * 60)
      lineas << "DTSTART;TZID=#{opciones[:zona]}:#{inicio.strftime('%Y%m%dT%H%M00')}"
      lineas << "DTEND;TZID=#{opciones[:zona]}:#{fin.strftime('%Y%m%dT%H%M00')}"
    end
    lineas << "LOCATION:#{ical(fila['lugar'])}" unless fila["lugar"].to_s.strip.empty?
    lineas << "DESCRIPTION:#{ical(fila['nota'])}" unless fila["nota"].to_s.strip.empty?
    opciones[:avisos].each do |dias|
      lineas += ["BEGIN:VALARM", "ACTION:DISPLAY",
                 "DESCRIPTION:#{ical(titulo)} en #{dias} día#{dias == 1 ? '' : 's'}",
                 "TRIGGER:-P#{dias}D", "END:VALARM"]
    end
    lineas << "END:VEVENT"
    eventos << [fecha, titulo, lineas]
  rescue ArgumentError => e
    errores += 1
    warn "Fila #{n}: #{e.message} (se omitió)"
  end
end

abort("No hay eventos válidos en #{entrada}.") if eventos.empty?

calendario = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//examenes-a-ics//ES",
              "CALSCALE:GREGORIAN", "X-WR-CALNAME:Evaluaciones"]
eventos.sort_by(&:first).each { |_, _, l| calendario.concat(l) }
calendario << "END:VCALENDAR"
File.write(salida, calendario.map { |l| plegar(l) }.join("\r\n") + "\r\n")

puts "✅ #{eventos.size} eventos guardados en #{salida}#{errores.positive? ? " (#{errores} filas con error)" : ''}"
puts
eventos.sort_by(&:first).each do |fecha, titulo, _|
  faltan = (fecha - Date.today).to_i
  cuando = faltan.negative? ? "ya pasó" : faltan.zero? ? "¡HOY!" : "en #{faltan} días"
  puts "  #{fecha.strftime('%d-%m-%Y')}  #{titulo.ljust(32)} #{cuando}"
end
