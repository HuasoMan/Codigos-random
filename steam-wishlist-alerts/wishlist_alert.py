#!/usr/bin/env python3
"""
Steam Wishlist Alerts
=====================

Revisa la wishlist pública de un usuario de Steam y envía un correo cuando
algún juego de la lista está en descuento.

- Usa solo la librería estándar de Python (no hay que instalar nada).
- Recuerda qué descuentos ya avisó (state.json), así no manda el mismo
  correo cada vez que se ejecuta. Vuelve a avisar si el descuento sube
  o si el juego sale de oferta y vuelve a entrar.
- Cada juego del correo trae un link a la tienda de Steam y a SteamDB
  para ver el historial de precios.

Configuración por variables de entorno (ver .env.example).

Uso:
    python wishlist_alert.py            # revisa y envía el correo
    python wishlist_alert.py --dry-run  # revisa y muestra el resultado sin enviar nada
"""

from __future__ import annotations

import argparse
import html
import json
import os
import smtplib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage
from pathlib import Path

WISHLIST_URL = "https://api.steampowered.com/IWishlistService/GetWishlist/v1/"
VANITY_URL = "https://api.steampowered.com/ISteamUser/ResolveVanityURL/v1/"
APPDETAILS_URL = "https://store.steampowered.com/api/appdetails"

USER_AGENT = "steam-wishlist-alerts/1.0 (+https://github.com/HuasoMan/codigos-random)"
BATCH_SIZE = 50          # appids por consulta de precios
PAUSE_SECONDS = 1.5      # pausa entre consultas para no saturar la tienda


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #

def load_dotenv(path: Path) -> None:
    """Carga un archivo .env simple (CLAVE=valor) sin pisar variables ya definidas."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def env(name: str, default: str | None = None, required: bool = False) -> str | None:
    value = os.environ.get(name, default)
    if required and not value:
        sys.exit(f"Falta la variable de entorno {name}. Revisa tu .env o los secrets.")
    return value


def get_json(url: str, params: dict, retries: int = 3) -> dict:
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(f"{url}?{query}", headers={"User-Agent": USER_AGENT})
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            # 429 = demasiadas consultas: esperamos más y reintentamos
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


# --------------------------------------------------------------------------- #
# Steam
# --------------------------------------------------------------------------- #

def resolve_steam_id(user: str, api_key: str | None) -> str:
    """Acepta un SteamID64 o un nombre de perfil personalizado (requiere API key)."""
    if user.isdigit() and len(user) == 17:
        return user
    if not api_key:
        sys.exit(
            "STEAM_USER no es un SteamID64 (17 dígitos). Para usar el nombre del perfil "
            "define STEAM_API_KEY, o pon directamente el SteamID64."
        )
    data = get_json(VANITY_URL, {"key": api_key, "vanityurl": user})
    result = data.get("response", {})
    if result.get("success") != 1:
        sys.exit(f"No se encontró el perfil de Steam '{user}'.")
    return result["steamid"]


def fetch_wishlist(steam_id: str) -> list[int]:
    data = get_json(WISHLIST_URL, {"steamid": steam_id})
    items = data.get("response", {}).get("items", [])
    if not items:
        print("La wishlist está vacía o es privada. Debe ser pública para poder leerla.")
    return [int(item["appid"]) for item in items]


def fetch_prices(appids: list[int], country: str) -> dict[int, dict]:
    """Devuelve {appid: price_overview} solo para los juegos que tienen precio."""
    prices: dict[int, dict] = {}
    for start in range(0, len(appids), BATCH_SIZE):
        batch = appids[start:start + BATCH_SIZE]
        data = get_json(APPDETAILS_URL, {
            "appids": ",".join(map(str, batch)),
            "cc": country,
            "filters": "price_overview",
        })
        for appid_str, info in (data or {}).items():
            if not info or not info.get("success"):
                continue
            details = info.get("data")
            # Si el juego es gratis o no está a la venta, Steam devuelve una lista vacía
            if isinstance(details, dict) and "price_overview" in details:
                prices[int(appid_str)] = details["price_overview"]
        if start + BATCH_SIZE < len(appids):
            time.sleep(PAUSE_SECONDS)
    return prices


def fetch_name(appid: int) -> str:
    try:
        data = get_json(APPDETAILS_URL, {"appids": appid, "filters": "basic"})
        return data[str(appid)]["data"]["name"]
    except Exception:
        return f"App {appid}"


# --------------------------------------------------------------------------- #
# Estado (para no repetir avisos)
# --------------------------------------------------------------------------- #

def load_state(path: Path) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"notified": {}}


def save_state(path: Path, state: dict) -> None:
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                    encoding="utf-8")


# --------------------------------------------------------------------------- #
# Correo
# --------------------------------------------------------------------------- #

def build_email(deals: list[dict]) -> tuple[str, str, str]:
    count = len(deals)
    subject = (f"🎮 {deals[0]['name']} está en descuento en Steam"
               if count == 1 else f"🎮 {count} juegos de tu wishlist están en descuento")

    text_lines = ["Juegos de tu wishlist de Steam en descuento:", ""]
    rows = []
    for d in deals:
        store = f"https://store.steampowered.com/app/{d['appid']}/"
        steamdb = f"https://steamdb.info/app/{d['appid']}/"
        text_lines.append(
            f"- {d['name']}: -{d['discount']}%  {d['initial_fmt']} -> {d['final_fmt']}\n"
            f"  Tienda: {store}\n  SteamDB: {steamdb}"
        )
        rows.append(
            "<tr>"
            f"<td style='padding:8px'><img src='https://cdn.cloudflare.steamstatic.com/steam/apps/{d['appid']}/capsule_184x69.jpg' "
            "width='184' height='69' alt=''></td>"
            f"<td style='padding:8px'><b>{html.escape(d['name'])}</b><br>"
            f"<a href='{store}'>Ver en Steam</a> · <a href='{steamdb}'>Historial en SteamDB</a></td>"
            f"<td style='padding:8px;background:#4c6b22;color:#beee11;font-weight:bold'>-{d['discount']}%</td>"
            f"<td style='padding:8px'><s style='color:#888'>{html.escape(d['initial_fmt'])}</s><br>"
            f"<b>{html.escape(d['final_fmt'])}</b></td>"
            "</tr>"
        )

    html_body = (
        "<div style='font-family:Arial,sans-serif'>"
        "<h2>Juegos de tu wishlist en descuento</h2>"
        f"<table style='border-collapse:collapse'>{''.join(rows)}</table>"
        "<p style='color:#888;font-size:12px'>Enviado por steam-wishlist-alerts.</p>"
        "</div>"
    )
    return subject, "\n".join(text_lines), html_body


def send_email(subject: str, text_body: str, html_body: str) -> None:
    host = env("SMTP_HOST", "smtp.gmail.com")
    port = int(env("SMTP_PORT", "587"))
    user = env("SMTP_USER", required=True)
    password = env("SMTP_PASSWORD", required=True)
    to_addrs = [a.strip() for a in env("EMAIL_TO", required=True).split(",") if a.strip()]
    from_addr = env("EMAIL_FROM", user)

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = ", ".join(to_addrs)
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=30) as smtp:
            smtp.login(user, password)
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as smtp:
            smtp.starttls()
            smtp.login(user, password)
            smtp.send_message(msg)


# --------------------------------------------------------------------------- #
# Programa principal
# --------------------------------------------------------------------------- #

def main() -> int:
    parser = argparse.ArgumentParser(description="Avisa por correo los descuentos de tu wishlist de Steam.")
    parser.add_argument("--dry-run", action="store_true", help="No envía correo ni guarda el estado.")
    parser.add_argument("--all", action="store_true",
                        help="Incluye todos los descuentos actuales, aunque ya se hayan avisado.")
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    load_dotenv(here / ".env")

    steam_id = resolve_steam_id(env("STEAM_USER", required=True), env("STEAM_API_KEY"))
    country = env("STEAM_COUNTRY", "cl")
    min_discount = int(env("MIN_DISCOUNT", "1"))
    state_path = Path(env("STATE_FILE", str(here / "state.json")))

    appids = fetch_wishlist(steam_id)
    print(f"Wishlist de {steam_id}: {len(appids)} juegos")
    if not appids:
        return 0

    prices = fetch_prices(appids, country)
    on_sale = {appid: p for appid, p in prices.items() if p.get("discount_percent", 0) >= min_discount}
    print(f"En descuento (>= {min_discount}%): {len(on_sale)}")

    state = load_state(state_path)
    notified: dict = state.setdefault("notified", {})

    deals = []
    for appid, p in on_sale.items():
        previous = notified.get(str(appid))
        is_new = previous is None or p["discount_percent"] > previous.get("discount", 0)
        if args.all or is_new:
            deals.append({
                "appid": appid,
                "name": fetch_name(appid),
                "discount": p["discount_percent"],
                "initial_fmt": p.get("initial_formatted") or p.get("final_formatted", ""),
                "final_fmt": p.get("final_formatted", ""),
            })

    deals.sort(key=lambda d: d["discount"], reverse=True)

    if deals:
        subject, text_body, html_body = build_email(deals)
        print(f"\n{subject}\n\n{text_body}\n")
        if args.dry_run:
            print("[dry-run] No se envió el correo.")
        else:
            send_email(subject, text_body, html_body)
            print("Correo enviado.")
    else:
        print("No hay descuentos nuevos que avisar.")

    if not args.dry_run:
        # Guardamos los descuentos vigentes; los que terminaron se borran
        # para volver a avisar si el juego entra de nuevo en oferta.
        state["notified"] = {
            str(appid): {"discount": p["discount_percent"], "final": p.get("final")}
            for appid, p in on_sale.items()
        }
        state["last_run"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        save_state(state_path, state)

    return 0


if __name__ == "__main__":
    sys.exit(main())
