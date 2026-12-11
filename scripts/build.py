#!/usr/bin/env python3
"""Convierte raw_<portal>.json (de scripts/actualizar_*.js) en data/listings.json.

- Descarta anuncios que ya no existen (ficha != 200 o redirigida).
- Calcula minutos a pie al gimnasio con OSRM (perfil foot, 80 m/min);
  si falla, haversine x 1,3.
- Deduplica por precio + m² + calle.
Uso: python3 scripts/build.py raw_idealista.json [raw_otro.json ...]
"""
import json, math, re, sys, time, urllib.request
from pathlib import Path

GYM = (40.420636, -3.674300)  # C/ Fernán González 41 (Nominatim)
MAX_MIN = 25                  # se guardan hasta 25 min; la web filtra a 15 por defecto
ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "walk_cache.json"
UA = {"User-Agent": "listing-map-script/1.0"}


def haversine(a, b):
    R = 6371000
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def walk_minutes(lat, lon, cache):
    key = f"{lat:.5f},{lon:.5f}"
    if key in cache:
        return cache[key]
    url = (f"https://routing.openstreetmap.de/routed-foot/route/v1/foot/"
           f"{GYM[1]},{GYM[0]};{lon},{lat}?overview=false")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
            dist = json.load(r)["routes"][0]["distance"]
        time.sleep(0.3)
    except Exception:
        dist = haversine(GYM, (lat, lon)) * 1.3
    cache[key] = round(dist / 80)
    return cache[key]


def num(s):
    m = re.search(r"[\d.]+", s or "")
    return int(m.group().replace(".", "")) if m else None


def planta_info(text):
    t = text.lower()
    if re.search(r"semis[oó]tano|s[oó]tano", t): return "Sótano", -1
    if "entreplanta" in t: return "Entreplanta", 0
    if re.search(r"\bbajo\b", t): return "Bajo", 0
    m = re.search(r"(\d+)ª planta", t)
    if m: return f"{m.group(1)}ª", int(m.group(1))
    if "ático" in t or "atico" in t: return "Ático", 5
    return None, None


def best_photos(urls):
    by_img = {}
    for u in urls:
        k = re.search(r"/(\d+)\.(jpg|webp)$", u)
        if not k: continue
        score = (u.endswith(".jpg"), "/WEB_DETAIL/" in u)
        if k.group(1) not in by_img or score > by_img[k.group(1)][0]:
            by_img[k.group(1)] = (score, u)
    return [v[1] for v in by_img.values()][:15]


def from_idealista(raw, cache):
    out = []
    seen = set()
    for o in raw["list"]:
        if o["id"] in seen: continue
        seen.add(o["id"])
        d = raw["det"].get(o["id"], {})
        url = f"https://www.idealista.com/inmueble/{o['id']}/"
        if d.get("status") != 200 or f"/inmueble/{o['id']}" not in (d.get("finalUrl") or ""):
            print("  descartado (ya no existe):", url); continue
        det = " · ".join(o.get("det", []))
        feat = " · ".join(d.get("feat", []))
        txt = " ".join([det, feat, " ".join(o.get("tags", [])), o.get("desc") or "", d.get("comentario") or ""])
        hab = num(next((x for x in o["det"] if "hab" in x), "")) or (0 if "estudio" in det.lower() else None)
        m2 = num(next((x for x in o["det"] if "m²" in x), ""))
        planta_txt = next((x for x in o["det"] if re.search(r"planta|bajo|s[oó]tano", x, re.I)), "") or feat
        planta, planta_num = planta_info(planta_txt)
        low = (det + " " + feat).lower()
        partes = (d.get("calle") or "").split(" | ")
        if partes and re.match(r"(Barrio|Distrito) ", partes[0]):
            partes = [""] + partes  # sin calle: el anunciante oculta la dirección
            d["aprox"] = True
        barrio = next((p.replace("Barrio ", "") for p in partes if p.startswith("Barrio ")), o["barrioSlug"].split("/")[1])
        lat, lon = d.get("lat"), d.get("lon")
        minutos = walk_minutes(lat, lon, cache) if lat else None
        if minutos is not None and minutos > MAX_MIN: continue
        out.append({
            "id": f"idealista-{o['id']}", "portal": "idealista", "url": url,
            "titulo": d.get("titulo") or o["titulo"], "calle": partes[0] if partes and partes[0] else None,
            "barrio": barrio, "precio": num(o["precio"]), "hab": hab, "m2": m2,
            "planta": (planta + (" ext." if "exterior" in low else " int." if "interior" in low else "")) if planta else None,
            "planta_num": planta_num,
            "exterior": True if "exterior" in low else False if "interior" in low else None,
            "ascensor": True if "con ascensor" in low else False if "sin ascensor" in low else None,
            "garaje": bool(re.search(r"garaje", txt, re.I)),
            "temporada": bool(d.get("temporada")) or bool(re.search(r"temporada|meses de estancia|estancia m[aá]xima|por meses", txt, re.I)),
            "ubicacion_aproximada": bool(d.get("aprox")),
            "lat": lat, "lon": lon, "minutos": minutos,
            "fotos": best_photos(d.get("fotos", [])),
            "fecha": raw["fecha"],
        })
    return out


def main(paths):
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    listings, portales, fechas = [], [], []
    for p in paths:
        raw = json.loads(Path(p).read_text())
        print(f"{p}: {len(raw['list'])} anuncios en listado")
        if raw["portal"] == "idealista":
            listings += from_idealista(raw, cache)
        portales.append(raw["portal"]); fechas.append(raw["fecha"])
    # dedupe entre portales
    uniq = {}
    for l in listings:
        k = (l["precio"], l["m2"], (l["calle"] or "").lower().split(",")[0])
        uniq.setdefault(k, l)
    listings = list(uniq.values())
    CACHE.write_text(json.dumps(cache))
    (ROOT / "data" / "listings.json").write_text(json.dumps(
        {"comprobado": min(fechas), "portales": portales, "listings": listings}, ensure_ascii=False, indent=1))
    print(f"→ data/listings.json: {len(listings)} anuncios (≤{MAX_MIN} min)")


if __name__ == "__main__":
    main(sys.argv[1:])
