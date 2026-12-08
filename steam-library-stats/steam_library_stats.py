#!/usr/bin/env python3
"""
Steam Library Stats ("Steam Wrapped")
=====================================

Analiza la biblioteca de Steam de un usuario y muestra:

- Horas totales jugadas (y cuántos días serían)
- Top de juegos más jugados
- Juegos que nunca abriste (el famoso backlog) y los que jugaste menos de 1 hora
- Lo que jugaste en las últimas 2 semanas
- Juegos que no tocas hace más de un año
- Valor aproximado de la biblioteca y costo por hora jugada (con precios actuales)
- Reparto de horas por sistema operativo (Windows / Linux-Steam Deck / Mac)

Además genera un archivo HTML tipo "Steam Wrapped" para ver o compartir.

Requisitos:
- Una API key de Steam: https://steamcommunity.com/dev/apikey
- El perfil y los "Detalles del juego" en público.

Uso:
    python steam_library_stats.py
    python steam_library_stats.py --user tu_nombre_de_perfil --top 15
    python steam_library_stats.py --no-prices      # más rápido, sin valor de la biblioteca
    python steam_library_stats.py --json
"""

from __future__ import annotations

import argparse
import html
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OWNED_GAMES_URL = "https://api.steampowered.com/IPlayerService/GetOwnedGames/v1/"
VANITY_URL = "https://api.steampowered.com/ISteamUser/ResolveVanityURL/v1/"
SUMMARY_URL = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/"
APPDETAILS_URL = "https://store.steampowered.com/api/appdetails"

USER_AGENT = "steam-library-stats/1.0 (+https://github.com/HuasoMan/codigos-random)"
BATCH_SIZE = 50
PAUSE_SECONDS = 1.5
ONE_YEAR = 365 * 24 * 3600


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #

def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_json(url: str, params: dict, retries: int = 3) -> dict:
    request = urllib.request.Request(f"{url}?{urllib.parse.urlencode(params)}",
                                     headers={"User-Agent": USER_AGENT})
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            if err.code == 403:
                sys.exit("Steam rechazó la API key (403). Revisa que STEAM_API_KEY esté bien.")
            if err.code == 429 and attempt < retries:
                time.sleep(30 * attempt)
                continue
            raise
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(5 * attempt)
                continue
            raise
    return {}


def hours(minutes: int) -> float:
    return round(minutes / 60, 1)


# --------------------------------------------------------------------------- #
# Steam
# --------------------------------------------------------------------------- #

def resolve_steam_id(user: str, key: str) -> str:
    if user.isdigit() and len(user) == 17:
        return user
    # Acepta también el link completo del perfil
    user = user.rstrip("/").split("/")[-1]
    if user.isdigit() and len(user) == 17:
        return user
    result = get_json(VANITY_URL, {"key": key, "vanityurl": user}).get("response", {})
    if result.get("success") != 1:
        sys.exit(f"No se encontró el perfil de Steam '{user}'.")
    return result["steamid"]


def fetch_profile_name(steam_id: str, key: str) -> str:
    try:
        players = get_json(SUMMARY_URL, {"key": key, "steamids": steam_id})["response"]["players"]
        return players[0]["personaname"]
    except Exception:
        return steam_id


def fetch_owned_games(steam_id: str, key: str) -> list[dict]:
    data = get_json(OWNED_GAMES_URL, {
        "key": key,
        "steamid": steam_id,
        "include_appinfo": 1,
        "include_played_free_games": 1,
    })
    games = data.get("response", {}).get("games", [])
    if not games:
        sys.exit("No se pudo leer la biblioteca. Revisa que el perfil y los "
                 "\"Detalles del juego\" estén en público en la privacidad de Steam.")
    return games


def fetch_prices(appids: list[int], country: str) -> dict[int, dict]:
    prices: dict[int, dict] = {}
    for start in range(0, len(appids), BATCH_SIZE):
        batch = appids[start:start + BATCH_SIZE]
        print(f"\r  Consultando precios... {min(start + BATCH_SIZE, len(appids))}/{len(appids)}",
              end="", file=sys.stderr)
        try:
            data = get_json(APPDETAILS_URL, {"appids": ",".join(map(str, batch)),
                                             "cc": country, "filters": "price_overview"})
        except Exception:
            continue
        for appid_str, info in (data or {}).items():
            details = (info or {}).get("data")
            if isinstance(details, dict) and "price_overview" in details:
                prices[int(appid_str)] = details["price_overview"]
        if start + BATCH_SIZE < len(appids):
            time.sleep(PAUSE_SECONDS)
    print(file=sys.stderr)
    return prices


# --------------------------------------------------------------------------- #
# Estadísticas
# --------------------------------------------------------------------------- #

def compute_stats(games: list[dict], prices: dict[int, dict] | None, top: int) -> dict:
    now = time.time()
    total_min = sum(g.get("playtime_forever", 0) for g in games)
    by_time = sorted(games, key=lambda g: g.get("playtime_forever", 0), reverse=True)

    never = [g for g in games if g.get("playtime_forever", 0) == 0]
    under_hour = [g for g in games if 0 < g.get("playtime_forever", 0) < 60]
    recent = sorted((g for g in games if g.get("playtime_2weeks", 0) > 0),
                    key=lambda g: g["playtime_2weeks"], reverse=True)
    forgotten = [g for g in games
                 if g.get("playtime_forever", 0) >= 60
                 and 0 < g.get("rtime_last_played", 0) < now - ONE_YEAR]

    platforms = {
        "Windows": sum(g.get("playtime_windows_forever", 0) for g in games),
        "Linux / Steam Deck": sum(g.get("playtime_linux_forever", 0) for g in games)
                              + sum(g.get("playtime_deck_forever", 0) for g in games),
        "Mac": sum(g.get("playtime_mac_forever", 0) for g in games),
    }

    top_share = (sum(g.get("playtime_forever", 0) for g in by_time[:top]) * 100 / total_min
                 if total_min else 0)

    stats = {
        "game_count": len(games),
        "total_hours": hours(total_min),
        "total_days": round(total_min / 60 / 24, 1),
        "top": [{"appid": g["appid"], "name": g.get("name", str(g["appid"])),
                 "hours": hours(g.get("playtime_forever", 0))} for g in by_time[:top]],
        "top_share_percent": round(top_share, 1),
        "never_played": len(never),
        "never_played_percent": round(len(never) * 100 / len(games), 1),
        "never_played_names": sorted(g.get("name", "") for g in never),
        "under_one_hour": len(under_hour),
        "recent": [{"name": g.get("name", ""), "hours": hours(g["playtime_2weeks"])} for g in recent],
        "forgotten_count": len(forgotten),
        "platforms": {k: hours(v) for k, v in platforms.items() if v > 0},
    }

    if prices is not None:
        priced = [g for g in games if g["appid"] in prices]
        value_cents = sum(prices[g["appid"]].get("initial", 0) for g in priced)
        played_min = sum(g.get("playtime_forever", 0) for g in priced)
        currency = next(iter(prices.values()), {}).get("currency", "")
        unplayed_value = sum(prices[g["appid"]].get("initial", 0) for g in priced
                             if g.get("playtime_forever", 0) == 0)

        best = sorted(
            (g for g in priced if g.get("playtime_forever", 0) >= 60 and prices[g["appid"]].get("initial")),
            key=lambda g: prices[g["appid"]]["initial"] / g["playtime_forever"],
        )
        stats["value"] = {
            "currency": currency,
            "priced_games": len(priced),
            "library_value": value_cents / 100,
            "unplayed_value": unplayed_value / 100,
            "cost_per_hour": round(value_cents / 100 / (played_min / 60), 2) if played_min else None,
            "best_value": [{"name": g.get("name", ""),
                            "cost_per_hour": round(prices[g["appid"]]["initial"] / 100
                                                   / (g["playtime_forever"] / 60), 2)}
                           for g in best[:5]],
        }
    return stats


def money(amount: float, currency: str) -> str:
    if currency in ("CLP", "COP", "JPY", "KRW"):
        return f"${amount:,.0f}".replace(",", ".") + f" {currency}"
    return f"{amount:,.2f} {currency}"


# --------------------------------------------------------------------------- #
# Salida
# --------------------------------------------------------------------------- #

def bar(value: float, maximum: float, width: int = 25) -> str:
    filled = round(value * width / maximum) if maximum else 0
    return "█" * filled + "░" * (width - filled)


def print_report(name: str, s: dict) -> None:
    print()
    print(f"  🎮  Steam Wrapped de {name}")
    print("  " + "─" * 56)
    print(f"  Juegos en la biblioteca: {s['game_count']}")
    print(f"  Horas totales:           {s['total_hours']:,} h  (≈ {s['total_days']} días seguidos)")
    print(f"  Nunca abiertos:          {s['never_played']} ({s['never_played_percent']}%)")
    print(f"  Jugados menos de 1 hora: {s['under_one_hour']}")
    print(f"  Olvidados (+1 año sin jugar): {s['forgotten_count']}")

    print(f"\n  Top {len(s['top'])} más jugados  ({s['top_share_percent']}% de tus horas)")
    maximum = s["top"][0]["hours"] if s["top"] else 0
    for i, g in enumerate(s["top"], 1):
        print(f"  {i:>2}. {g['name'][:32]:<32} {g['hours']:>8,} h  {bar(g['hours'], maximum)}")

    if s["recent"]:
        print("\n  Últimas 2 semanas")
        for g in s["recent"]:
            print(f"   • {g['name'][:40]:<40} {g['hours']} h")

    if len(s["platforms"]) > 1:
        print("\n  Horas por plataforma")
        for plat, h in s["platforms"].items():
            print(f"   • {plat:<20} {h:,} h")

    if "value" in s:
        v = s["value"]
        c = v["currency"]
        print("\n  Valor de la biblioteca (precios actuales sin descuento)")
        print(f"   • Valor total:        {money(v['library_value'], c)}  ({v['priced_games']} juegos con precio)")
        print(f"   • En juegos sin abrir: {money(v['unplayed_value'], c)}")
        if v["cost_per_hour"] is not None:
            print(f"   • Costo por hora:     {money(v['cost_per_hour'], c)}")
        if v["best_value"]:
            print("   • Los que más rindieron (menor costo por hora):")
            for g in v["best_value"]:
                print(f"       {g['name'][:36]:<36} {money(g['cost_per_hour'], c)}/h")
    print()


def build_html(name: str, s: dict) -> str:
    e = html.escape
    maximum = s["top"][0]["hours"] if s["top"] else 1
    top_rows = "".join(
        f"<div class='row'><span class='n'>{i}</span>"
        f"<img src='https://cdn.cloudflare.steamstatic.com/steam/apps/{g['appid']}/capsule_184x69.jpg' alt=''>"
        f"<div class='bar-wrap'><div class='title'>{e(g['name'])}</div>"
        f"<div class='bar' style='width:{max(2, g['hours'] * 100 / maximum):.1f}%'></div></div>"
        f"<span class='h'>{g['hours']:,} h</span></div>"
        for i, g in enumerate(s["top"], 1)
    )
    cards = [
        ("Horas totales", f"{s['total_hours']:,}", f"≈ {s['total_days']} días seguidos"),
        ("Juegos", s["game_count"], f"{s['never_played']} sin abrir ({s['never_played_percent']}%)"),
        ("Menos de 1 hora", s["under_one_hour"], "les diste una oportunidad... corta"),
        ("Olvidados", s["forgotten_count"], "más de un año sin jugarlos"),
    ]
    if "value" in s and s["value"]["cost_per_hour"] is not None:
        v = s["value"]
        cards.append(("Valor de la biblioteca", money(v["library_value"], v["currency"]),
                      f"{money(v['cost_per_hour'], v['currency'])} por hora jugada"))
    card_html = "".join(
        f"<div class='card'><div class='label'>{e(str(a))}</div>"
        f"<div class='big'>{e(str(b))}</div><div class='sub'>{e(str(c))}</div></div>"
        for a, b, c in cards
    )
    recent = "".join(f"<li>{e(g['name'])} <b>{g['hours']} h</b></li>" for g in s["recent"]) \
        or "<li>Nada en las últimas 2 semanas 😴</li>"

    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Steam Wrapped de {e(name)}</title>
<style>
  body{{margin:0;font-family:"Segoe UI",Arial,sans-serif;background:#0e141b;color:#c7d5e0}}
  main{{max-width:900px;margin:auto;padding:32px 20px}}
  h1{{font-size:40px;margin:0;color:#fff}} h1 span{{color:#66c0f4}}
  h2{{color:#fff;margin-top:40px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-top:24px}}
  .card{{background:linear-gradient(135deg,#1b2838,#2a475e);border-radius:12px;padding:18px}}
  .label{{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:#8f98a0}}
  .big{{font-size:32px;font-weight:700;color:#fff;margin:6px 0}}
  .sub{{font-size:13px;color:#8f98a0}}
  .row{{display:flex;align-items:center;gap:12px;margin:10px 0}}
  .row img{{width:120px;border-radius:4px}}
  .n{{width:24px;text-align:right;color:#66c0f4;font-weight:700}}
  .bar-wrap{{flex:1}} .title{{font-size:14px;margin-bottom:4px;color:#fff}}
  .bar{{height:10px;border-radius:5px;background:linear-gradient(90deg,#66c0f4,#a4d007)}}
  .h{{width:90px;text-align:right;font-weight:600}}
  ul{{line-height:1.8}} footer{{margin-top:40px;font-size:12px;color:#56707f}}
</style></head>
<body><main>
  <h1>Steam Wrapped de <span>{e(name)}</span></h1>
  <div class="grid">{card_html}</div>
  <h2>Tus juegos más jugados</h2>
  {top_rows}
  <h2>Últimas 2 semanas</h2>
  <ul>{recent}</ul>
  <footer>Generado con steam-library-stats · {time.strftime('%d-%m-%Y')}</footer>
</main></body></html>
"""


# --------------------------------------------------------------------------- #
# Programa principal
# --------------------------------------------------------------------------- #

def main() -> int:
    parser = argparse.ArgumentParser(description="Estadísticas de tu biblioteca de Steam.")
    parser.add_argument("--user", help="SteamID64, nombre personalizado o link del perfil (o STEAM_USER)")
    parser.add_argument("--top", type=int, default=10, help="Cuántos juegos mostrar en el top (default 10)")
    parser.add_argument("--country", default=None, help="País para los precios (default: cl)")
    parser.add_argument("--no-prices", action="store_true", help="No calcular el valor de la biblioteca")
    parser.add_argument("--html", default="steam_wrapped.html", help="Archivo HTML de salida ('' para no generarlo)")
    parser.add_argument("--json", action="store_true", help="Muestra el resultado en JSON")
    args = parser.parse_args()

    load_dotenv(Path(__file__).resolve().parent / ".env")
    key = os.environ.get("STEAM_API_KEY")
    user = args.user or os.environ.get("STEAM_USER")
    if not key:
        sys.exit("Falta STEAM_API_KEY. Consíguela en https://steamcommunity.com/dev/apikey y ponla en .env")
    if not user:
        sys.exit("Falta el usuario: usa --user o define STEAM_USER en .env")

    steam_id = resolve_steam_id(user, key)
    name = fetch_profile_name(steam_id, key)
    games = fetch_owned_games(steam_id, key)

    prices = None
    if not args.no_prices:
        country = args.country or os.environ.get("STEAM_COUNTRY", "cl")
        prices = fetch_prices([g["appid"] for g in games], country)

    stats = compute_stats(games, prices, args.top)

    if args.json:
        print(json.dumps({"name": name, "steam_id": steam_id, **stats}, indent=2, ensure_ascii=False))
    else:
        print_report(name, stats)

    if args.html:
        Path(args.html).write_text(build_html(name, stats), encoding="utf-8")
        if not args.json:
            print(f"  📄 Resumen guardado en {Path(args.html).resolve()}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
