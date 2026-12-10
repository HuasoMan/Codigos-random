// dupfinder: encuentra archivos duplicados en una carpeta (fotos, descargas, música...).
//
// Primero agrupa por tamaño y solo calcula el hash SHA-256 de los archivos que
// tienen el mismo tamaño, así es rápido incluso con miles de archivos.
//
// Uso:
//
//	go run . ~/Fotos
//	go run . -min 100k -json ~/Descargas
//	go run . -mover duplicados/ ~/Fotos   // mueve las copias (deja el más antiguo)
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
)

type grupo struct {
	Hash     string   `json:"hash"`
	Tamano   int64    `json:"tamano"`
	Archivos []string `json:"archivos"`
}

func parseTamano(s string) int64 {
	s = strings.ToLower(strings.TrimSpace(s))
	mult := int64(1)
	switch {
	case strings.HasSuffix(s, "k"):
		mult, s = 1<<10, strings.TrimSuffix(s, "k")
	case strings.HasSuffix(s, "m"):
		mult, s = 1<<20, strings.TrimSuffix(s, "m")
	case strings.HasSuffix(s, "g"):
		mult, s = 1<<30, strings.TrimSuffix(s, "g")
	}
	n, err := strconv.ParseInt(s, 10, 64)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Tamaño inválido: %s\n", s)
		os.Exit(1)
	}
	return n * mult
}

func humano(b int64) string {
	const u = 1024
	if b < u {
		return fmt.Sprintf("%d B", b)
	}
	div, exp := int64(u), 0
	for n := b / u; n >= u; n /= u {
		div *= u
		exp++
	}
	return fmt.Sprintf("%.1f %cB", float64(b)/float64(div), "KMGTPE"[exp])
}

func hashArchivo(ruta string) (string, error) {
	f, err := os.Open(ruta)
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := sha256.New()
	if _, err := io.Copy(h, f); err != nil {
		return "", err
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func modTime(ruta string) int64 {
	if info, err := os.Stat(ruta); err == nil {
		return info.ModTime().UnixNano()
	}
	return 0
}

func main() {
	minStr := flag.String("min", "1", "tamaño mínimo a considerar (ej: 500, 100k, 2m)")
	comoJSON := flag.Bool("json", false, "mostrar resultado en JSON")
	mover := flag.String("mover", "", "mover los duplicados a esta carpeta (se conserva el más antiguo)")
	flag.Usage = func() {
		fmt.Fprintf(os.Stderr, "Uso: dupfinder [opciones] carpeta...\n\n")
		flag.PrintDefaults()
	}
	flag.Parse()
	if flag.NArg() == 0 {
		flag.Usage()
		os.Exit(1)
	}
	minimo := parseTamano(*minStr)

	porTamano := map[int64][]string{}
	total := 0
	for _, raiz := range flag.Args() {
		filepath.WalkDir(raiz, func(ruta string, d fs.DirEntry, err error) error {
			if err != nil {
				return nil
			}
			if d.IsDir() {
				if strings.HasPrefix(d.Name(), ".") && ruta != raiz {
					return filepath.SkipDir
				}
				return nil
			}
			if !d.Type().IsRegular() {
				return nil
			}
			info, err := d.Info()
			if err != nil || info.Size() < minimo {
				return nil
			}
			porTamano[info.Size()] = append(porTamano[info.Size()], ruta)
			total++
			return nil
		})
	}

	var grupos []grupo
	for tam, rutas := range porTamano {
		if len(rutas) < 2 {
			continue
		}
		porHash := map[string][]string{}
		for _, r := range rutas {
			if h, err := hashArchivo(r); err == nil {
				porHash[h] = append(porHash[h], r)
			}
		}
		for h, iguales := range porHash {
			if len(iguales) > 1 {
				sort.Slice(iguales, func(i, j int) bool { return modTime(iguales[i]) < modTime(iguales[j]) })
				grupos = append(grupos, grupo{h, tam, iguales})
			}
		}
	}
	sort.Slice(grupos, func(i, j int) bool {
		return grupos[i].Tamano*int64(len(grupos[i].Archivos)) > grupos[j].Tamano*int64(len(grupos[j].Archivos))
	})

	var recuperable int64
	for _, g := range grupos {
		recuperable += g.Tamano * int64(len(g.Archivos)-1)
	}

	if *comoJSON {
		json.NewEncoder(os.Stdout).Encode(map[string]any{"grupos": grupos, "bytes_recuperables": recuperable})
	} else {
		fmt.Printf("Revisé %d archivos.\n\n", total)
		for i, g := range grupos {
			fmt.Printf("Grupo %d · %s cada uno\n", i+1, humano(g.Tamano))
			for j, a := range g.Archivos {
				marca := "  copia   "
				if j == 0 {
					marca = "  original"
				}
				fmt.Printf("%s  %s\n", marca, a)
			}
			fmt.Println()
		}
		if len(grupos) == 0 {
			fmt.Println("No hay archivos duplicados 🎉")
		} else {
			fmt.Printf("%d grupos de duplicados. Podrías liberar %s.\n", len(grupos), humano(recuperable))
		}
	}

	if *mover != "" && len(grupos) > 0 {
		os.MkdirAll(*mover, 0o755)
		movidos := 0
		for _, g := range grupos {
			for _, copia := range g.Archivos[1:] {
				destino := filepath.Join(*mover, filepath.Base(copia))
				for n := 1; ; n++ {
					if _, err := os.Stat(destino); os.IsNotExist(err) {
						break
					}
					ext := filepath.Ext(copia)
					destino = filepath.Join(*mover, fmt.Sprintf("%s_%d%s", strings.TrimSuffix(filepath.Base(copia), ext), n, ext))
				}
				if err := os.Rename(copia, destino); err == nil {
					movidos++
				}
			}
		}
		fmt.Printf("Moví %d copias a %s (revísalas antes de borrarlas).\n", movidos, *mover)
	}
}
