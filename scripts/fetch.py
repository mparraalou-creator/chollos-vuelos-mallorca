"""Descarga el precio más barato por día (Ryanair y Volotea) PMI <-> destinos en España.

Escribe docs/data.json. Solo usa la librería estándar de Python.
Uso:  python scripts/fetch.py            (datos reales)
      python scripts/fetch.py --demo     (datos inventados, para probar la web)
"""
import datetime as dt
import json
import random
import sys
import time
import urllib.request
from pathlib import Path

ORIGIN = "PMI"
DAYS_AHEAD = 330  # Ryanair devuelve todo el horario publicado (~10 meses) en una petición
OUT = Path(__file__).resolve().parent.parent / "docs" / "data.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "es-ES,es;q=0.9",
}

# Aeropuertos españoles (por si la API de rutas no dice el país)
SPAIN = {
    "MAD": "Madrid", "BCN": "Barcelona", "VLC": "Valencia", "AGP": "Málaga",
    "SVQ": "Sevilla", "BIO": "Bilbao", "SCQ": "Santiago", "VGO": "Vigo",
    "OVD": "Asturias", "SDR": "Santander", "ALC": "Alicante", "MJV": "Murcia",
    "RMU": "Murcia", "GRX": "Granada", "XRY": "Jerez", "LEI": "Almería",
    "ZAZ": "Zaragoza", "VLL": "Valladolid", "REU": "Reus", "GRO": "Girona",
    "IBZ": "Ibiza", "MAH": "Menorca", "LCG": "A Coruña", "PNA": "Pamplona",
    "EAS": "San Sebastián", "VIT": "Vitoria", "BJZ": "Badajoz", "LEN": "León",
    "SLM": "Salamanca", "CDT": "Castellón", "TFN": "Tenerife Norte",
    "TFS": "Tenerife Sur", "LPA": "Gran Canaria", "ACE": "Lanzarote",
    "FUE": "Fuerteventura", "SPC": "La Palma", "LGR": "Logroño",
}
FARE_URL = ("https://www.ryanair.com/api/farfnd/v4/oneWayFares/{a}/{b}/cheapestPerDay"
            "?outboundDateFrom={d1}&outboundDateTo={d2}&currency=EUR&market=es-es")


def get_json(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def destinations():
    url = f"https://www.ryanair.com/api/views/locate/searchWidget/routes/es/airport/{ORIGIN}"
    try:
        routes = get_json(url)
        found = {}
        for r in routes:
            a = r.get("arrivalAirport", {})
            code = a.get("code")
            country = (a.get("country") or {}).get("code", "").lower()
            if code and (country == "es" or code in SPAIN):
                found[code] = SPAIN.get(code) or a.get("name") or code
        if found:
            return found
        print("Aviso: la API de rutas no devolvió destinos españoles; uso la lista fija")
    except Exception as e:  # noqa: BLE001
        print(f"Aviso: no pude leer las rutas ({e}); uso la lista fija")
    return dict(SPAIN)


def fares(a, b):
    d1 = dt.date.today()
    d2 = d1 + dt.timedelta(days=DAYS_AHEAD - 1)
    try:
        data = get_json(FARE_URL.format(a=a, b=b, d1=d1.isoformat(), d2=d2.isoformat()))
    except Exception as e:  # noqa: BLE001
        print(f"  error {a}->{b}: {e}")
        return None
    res = {}
    for f in (data.get("outbound") or {}).get("fares", []):
        price = (f.get("price") or {}).get("value")
        if price is None or f.get("soldOut") or f.get("unavailable"):
            continue
        res[f["day"]] = {"p": round(float(price), 2), "air": "FR",
                         "t": (f.get("departureDate") or "")[11:16],
                         "a": (f.get("arrivalDate") or "")[:16]}  # fecha+hora: puede ser el día siguiente
    return res


VUELING_STATIONS = "https://static.vueling.com/corporativeCMS/Stations/es-ES.json"


def vueling_routes():
    """Destinos en España que Vueling vende desde ORIGIN (lista pública, sin precios).
    Solo se usa para el generador de consultas a Claude en Chrome."""
    try:
        req = urllib.request.Request(VUELING_STATIONS, headers={
            **HEADERS, "Origin": "https://www.vueling.com", "Referer": "https://www.vueling.com/"})
        with urllib.request.urlopen(req, timeout=30) as r:
            stations = json.loads(r.read().decode("utf-8"))["stations"]["value"]
    except Exception as e:  # noqa: BLE001
        print(f"Aviso: no pude leer las rutas de Vueling ({e})")
        return []
    for s in stations:
        if s.get("code") != ORIGIN:
            continue
        out = [{"code": r["code"], "name": r.get("name") or r["code"], "direct": not r.get("isConnection")}
               for r in s.get("routes", [])
               if r.get("countryCode") == "ES" and not r.get("isMac") and r.get("isResidents")]
        print(f"Vueling: {len(out)} destinos en España")
        return sorted(out, key=lambda r: r["name"])
    return []


VOLOTEA = "https://json.volotea.com/dist"


def volotea():
    """Vuelos directos de Volotea PMI <-> España. Archivos públicos con todos los vuelos
    de cada ruta (hora y precio). Se usa la tarifa pública (FareType R), no la de socios."""
    try:
        stations = get_json(f"{VOLOTEA}/stations/stations.json?v=1")
    except Exception as e:  # noqa: BLE001
        print(f"Aviso: no pude leer las rutas de Volotea ({e})")
        return {}, 1
    markets = (stations.get(ORIGIN) or {}).get("Markets") or {}
    dests = [c for c, m in markets.items()
             if m.get("Enabled") and m.get("FlightType") in ("Direct", "Both")
             and (stations.get(c) or {}).get("Country") == "ES"]
    today = dt.date.today().isoformat()
    iso = lambda s: f"{s[0:4]}-{s[4:6]}-{s[6:8]}T{s[8:10]}:{s[10:12]}"  # 202705302035 -> ISO
    result, errors = {}, 0
    for code in sorted(dests):
        pair = "-".join(sorted([ORIGIN, code]))
        try:
            data = get_json(f"{VOLOTEA}/schedule/{pair}_schedule.json?v=1")
        except Exception as e:  # noqa: BLE001
            print(f"  error Volotea {pair}: {e}")
            errors += 1
            continue
        legs = {}
        for key in (f"{ORIGIN}-{code}", f"{code}-{ORIGIN}"):
            best = {}
            for fl in data.get(key) or []:
                if fl.get("ConnectionInformation") or not fl.get("AvailableSeats"):
                    continue
                reg = [p["PriceWithFee"] for p in fl.get("Prices") or [] if p.get("FareType") == "R"]
                dep = fl.get("Departure") or ""
                if not reg or len(dep) < 12:
                    continue
                day = iso(dep)[:10]
                if day < today:
                    continue
                if day not in best or reg[0] < best[day]["p"]:
                    best[day] = {"p": round(float(reg[0]), 2), "air": "V7",
                                 "t": iso(dep)[11:16], "a": iso(fl.get("Arrival") or dep)}
            legs[key] = best
        out, back = legs[f"{ORIGIN}-{code}"], legs[f"{code}-{ORIGIN}"]
        print(f"Volotea {code}: {len(out)} días ida, {len(back)} días vuelta")
        if out and back:
            result[code] = {"name": SPAIN.get(code, code), "out": out, "in": back}
    return result, errors


def merge(a, b):
    """Une rutas de dos aerolíneas: por destino y día se queda el vuelo más barato."""
    for code, r in b.items():
        if code not in a:
            a[code] = r
            continue
        for leg in ("out", "in"):
            for day, f in r[leg].items():
                if day not in a[code][leg] or f["p"] < a[code][leg][day]["p"]:
                    a[code][leg][day] = f
    return a


def real():
    dests = destinations()
    result, errors = {}, 0
    for code, name in sorted(dests.items()):
        out = fares(ORIGIN, code)
        back = fares(code, ORIGIN)
        if out is None or back is None:
            errors += 1
        out, back = out or {}, back or {}
        time.sleep(0.4)
        if out and back:
            result[code] = {"name": name, "out": out, "in": back}
        print(f"{code} {name}: {len(out)} días ida, {len(back)} días vuelta")
    vo, vo_err = volotea()
    result, errors = merge(result, vo), errors + vo_err
    if not result:
        sys.exit("ERROR: no se obtuvo ningún precio (¿Ryanair bloqueó la petición?)")
    return result, errors


def demo():
    rnd = random.Random(42)
    start = dt.date.today()
    result = {}
    for code in ["MAD", "BCN", "VLC", "AGP", "SVQ", "BIO", "SCQ", "ALC", "ZAZ", "IBZ"]:
        out, back = {}, {}
        for n in range(80):
            d = (start + dt.timedelta(days=n)).isoformat()
            if rnd.random() < 0.8:
                out[d] = {"p": round(rnd.choice([14.99, 19.99, 24.99, 29.99, 39.99, 49.99, 69.99, 89.99]), 2), "t": "07:15"}
            if rnd.random() < 0.8:
                back[d] = {"p": round(rnd.choice([14.99, 19.99, 24.99, 29.99, 39.99, 49.99, 69.99, 89.99]), 2), "t": "21:40"}
        result[code] = {"name": SPAIN[code], "out": out, "in": back}
    return result, 0


def main():
    is_demo = "--demo" in sys.argv
    routes, errors = demo() if is_demo else real()
    vy = [] if is_demo else vueling_routes()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "origin": ORIGIN,
        "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
        "demo": is_demo,
        "errors": errors,
        "routes": routes,
        "vueling": vy,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Guardado {OUT} ({len(routes)} destinos, {errors} rutas con error)")


if __name__ == "__main__":
    main()
