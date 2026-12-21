// pingmon: vigila tu conexión a internet y registra cada corte y cada pico de lag.
// Ideal para tener pruebas cuando le reclamas a la compañía de internet,
// o para saber si el lag en el juego era tuyo o del servidor.
//
// No necesita permisos de administrador: mide el tiempo que tarda en abrir una
// conexión TCP (en vez de un ping ICMP).
//
// Uso:
//
//	go run .                                    // vigila 1.1.1.1, 8.8.8.8 y google.com
//	go run . -cada 2s -lag 150ms -csv red.csv
//	go run . -host 192.168.1.1:80 -host steamcommunity.com:443
package main

import (
	"encoding/csv"
	"flag"
	"fmt"
	"net"
	"os"
	"os/signal"
	"sort"
	"strings"
	"sync"
	"time"
)

type listaHosts []string

func (l *listaHosts) String() string     { return strings.Join(*l, ",") }
func (l *listaHosts) Set(v string) error { *l = append(*l, v); return nil }

type resultado struct {
	host string
	rtt  time.Duration
	err  error
}

func medir(host string, timeout time.Duration) resultado {
	inicio := time.Now()
	c, err := net.DialTimeout("tcp", host, timeout)
	if err != nil {
		return resultado{host, 0, err}
	}
	c.Close()
	return resultado{host, time.Since(inicio), nil}
}

func percentil(v []time.Duration, p float64) time.Duration {
	if len(v) == 0 {
		return 0
	}
	s := append([]time.Duration(nil), v...)
	sort.Slice(s, func(i, j int) bool { return s[i] < s[j] })
	return s[int(float64(len(s)-1)*p)]
}

func ms(d time.Duration) string { return fmt.Sprintf("%.0f ms", float64(d.Microseconds())/1000) }

func main() {
	var hosts listaHosts
	cada := flag.Duration("cada", time.Second, "cada cuánto medir")
	lag := flag.Duration("lag", 200*time.Millisecond, "sobre este tiempo se considera pico de lag")
	timeout := flag.Duration("timeout", 2*time.Second, "tiempo máximo de espera por intento")
	archivo := flag.String("csv", "", "guardar todas las mediciones en este CSV")
	flag.Var(&hosts, "host", "host:puerto a vigilar (se puede repetir)")
	flag.Parse()
	if len(hosts) == 0 {
		hosts = listaHosts{"1.1.1.1:443", "8.8.8.8:443", "google.com:443"}
	}

	var w *csv.Writer
	if *archivo != "" {
		f, err := os.OpenFile(*archivo, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o644)
		if err != nil {
			fmt.Fprintln(os.Stderr, "No pude abrir el CSV:", err)
			os.Exit(1)
		}
		defer f.Close()
		w = csv.NewWriter(f)
		if info, _ := f.Stat(); info.Size() == 0 {
			w.Write([]string{"fecha", "host", "ms", "estado"})
		}
		defer w.Flush()
	}

	fmt.Printf("Vigilando %s cada %s (lag > %s). Ctrl+C para terminar.\n\n", hosts.String(), *cada, *lag)

	var (
		todos      []time.Duration
		mediciones int
		fallidas   int
		picos      int
		caidaDesde time.Time
		cortes     []time.Duration
		inicio     = time.Now()
		salir      = make(chan os.Signal, 1)
		tick       = time.NewTicker(*cada)
	)
	signal.Notify(salir, os.Interrupt)

	resumen := func() {
		fmt.Printf("\n\n──────── Resumen (%s) ────────\n", time.Since(inicio).Round(time.Second))
		fmt.Printf("Mediciones: %d · sin respuesta: %d (%.1f%%)\n", mediciones, fallidas, 100*float64(fallidas)/float64(max(mediciones, 1)))
		if len(todos) > 0 {
			fmt.Printf("Latencia: mediana %s · p95 %s · máx %s\n", ms(percentil(todos, .5)), ms(percentil(todos, .95)), ms(percentil(todos, 1)))
		}
		fmt.Printf("Picos de lag: %d\n", picos)
		if len(cortes) == 0 {
			fmt.Println("Cortes de internet: ninguno 🎉")
		} else {
			var total time.Duration
			for _, c := range cortes {
				total += c
			}
			fmt.Printf("Cortes de internet: %d (en total %s sin conexión)\n", len(cortes), total.Round(time.Second))
		}
	}

	for {
		select {
		case <-salir:
			if !caidaDesde.IsZero() {
				cortes = append(cortes, time.Since(caidaDesde))
			}
			resumen()
			return
		case ahora := <-tick.C:
			var wg sync.WaitGroup
			res := make([]resultado, len(hosts))
			for i, h := range hosts {
				wg.Add(1)
				go func(i int, h string) { defer wg.Done(); res[i] = medir(h, *timeout) }(i, h)
			}
			wg.Wait()

			ok := 0
			var mejor time.Duration
			for _, r := range res {
				mediciones++
				estado := "ok"
				if r.err != nil {
					fallidas++
					estado = "sin respuesta"
				} else {
					ok++
					todos = append(todos, r.rtt)
					if mejor == 0 || r.rtt < mejor {
						mejor = r.rtt
					}
					if r.rtt > *lag {
						estado = "lag"
					}
				}
				if w != nil {
					w.Write([]string{ahora.Format(time.RFC3339), r.host, fmt.Sprintf("%.1f", float64(r.rtt.Microseconds())/1000), estado})
				}
			}
			if w != nil {
				w.Flush()
			}

			hora := ahora.Format("15:04:05")
			switch {
			case ok == 0 && caidaDesde.IsZero():
				caidaDesde = ahora
				fmt.Printf("\r\033[K%s  🔴 SIN INTERNET\n", hora)
			case ok > 0 && !caidaDesde.IsZero():
				d := ahora.Sub(caidaDesde)
				cortes = append(cortes, d)
				caidaDesde = time.Time{}
				fmt.Printf("\r\033[K%s  🟢 Volvió la conexión (estuvo caída %s)\n", hora, d.Round(time.Second))
			case ok > 0 && mejor > *lag:
				picos++
				fmt.Printf("\r\033[K%s  🟡 Pico de lag: %s\n", hora, ms(mejor))
			}
			if ok > 0 {
				fmt.Printf("\r\033[K%s  %s  (%d/%d responden)", hora, ms(mejor), ok, len(hosts))
			}
		}
	}
}
