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
            "fecha": raw["fecha"], "tambien_en": [],
        })
    return out


def mk(portal, id_, url, *, precio, hab, m2, lat, lon, cache, raw, titulo=None, calle=None, barrio=None,
       planta_txt="", exterior=None, ascensor=None, garaje=False, temporada=False, aprox=False, fotos=()):
    planta, planta_num = planta_info(planta_txt or "")
    if planta and exterior is not None:
        planta += " ext." if exterior else " int."
    minutos = walk_minutes(lat, lon, cache) if lat else None
    return {"id": f"{portal}-{id_}", "portal": portal, "url": url, "titulo": titulo, "calle": calle,
            "barrio": barrio, "precio": precio, "hab": hab, "m2": m2 or None, "planta": planta,
            "planta_num": planta_num, "exterior": exterior, "ascensor": ascensor, "garaje": bool(garaje),
            "temporada": bool(temporada), "ubicacion_aproximada": bool(aprox), "lat": lat, "lon": lon,
            "minutos": minutos, "fotos": list(fotos)[:15], "fecha": raw["fecha"], "tambien_en": []}


TEMP_RE = re.compile(r"temporada|temporal|meses de estancia|estancia m[aá]xima|estancia m[ií]nima|por meses", re.I)
FC_FLOOR = {1: "Sótano", 2: "Semisótano", 3: "Bajo", 4: "Entreplanta", 5: "1ª planta"}  # 5 = principal


def from_fotocasa(raw, cache):
    out = []
    for o in raw["items"]:
        f = o.get("floor")
        ptxt = FC_FLOOR.get(f, f"{f - 5}ª planta" if f and f > 5 else "")
        out.append(mk("fotocasa", o["id"], o["url"], precio=o["precio"], hab=o.get("hab"), m2=o.get("m2"),
                      lat=o["lat"], lon=o["lon"], cache=cache, raw=raw, barrio=o.get("barrio"),
                      titulo="Calle no indicada", planta_txt=ptxt,
                      exterior=True if o.get("ext") else None, ascensor=True if o.get("asc") else None,
                      garaje=o.get("garaje"), temporada=o.get("temp") or TEMP_RE.search(o.get("desc") or ""),
                      aprox=not o.get("acc"), fotos=o.get("fotos", [])))
    return out


def from_pisoscom(raw, cache):
    out = []
    for o in raw["items"]:
        feat = " · ".join(o.get("feat", []))
        low = feat.lower()
        hab = num(next((x for x in o["feat"] if x.startswith("Habitaciones:")), "")) or 0
        m2 = num(next((x for x in o["feat"] if x.startswith("Superficie construida")), ""))
        calle = re.sub(r"^.*? en alquiler en ", "", o.get("titulo") or "")
        sub = o.get("sub") or ""
        out.append(mk("pisos.com", re.search(r"-(\d+)_", o["url"]).group(1), o["url"], precio=num(o["precio"]),
                      hab=hab, m2=m2, lat=o["lat"], lon=o["lon"], cache=cache, raw=raw,
                      titulo=o.get("titulo"), calle=calle, barrio=sub.split(" (")[0],
                      planta_txt=next((x for x in o["feat"] if x.startswith("Planta:")), "").replace("Planta: ", "") + " planta"
                                 if any(x.startswith("Planta:") for x in o["feat"]) else (o.get("desc") or "")[:0],
                      exterior=True if "exterior" in low else False if "interior" in low else None,
                      ascensor=True if "ascensor" in low else None, garaje="garaje" in low,
                      temporada=o.get("temp") or "temporada" in low or TEMP_RE.search(o.get("desc") or ""),
                      aprox=o.get("circle") == "True", fotos=o.get("fotos", [])))
    return out


def from_enalquiler(raw, cache):
    out = []
    for o in raw["items"]:
        txt = " ".join([o.get("titulo") or "", o.get("desc") or ""])
        out.append(mk("enalquiler", re.search(r"_(\d+)\.html", o["url"]).group(1), o["url"], precio=o["precio"],
                      hab=o["hab"], m2=o.get("m2"), lat=o["lat"], lon=o["lon"], cache=cache, raw=raw,
                      titulo=o.get("titulo"), planta_txt=txt,
                      exterior=True if re.search(r"\bexterior", txt, re.I) else None,
                      ascensor=True if re.search(r"ascensor", txt, re.I) else None,
                      garaje=re.search(r"garaje", txt, re.I), temporada=TEMP_RE.search(txt),
                      fotos=o.get("fotos", [])))
    return out


def from_spotahome(raw, cache):
    out = []
    for o in raw["items"]:
        hashes = list(dict.fromkeys(f.rsplit(".", 1)[0] for f in o.get("fotos", [])))
        fotos = [f"https://photos.spotahome.com/pt_640_480/{h}.jpg" for h in hashes]
        out.append(mk("spotahome", o["id"], o["url"], precio=o["precio"], hab=o["hab"], m2=o.get("m2"),
                      lat=o["lat"], lon=o["lon"], cache=cache, raw=raw, titulo=o.get("name"), calle=o.get("addr"),
                      temporada=True, fotos=fotos))  # la planta no es fiable en el texto de Spotahome
    return out


PARSERS = {"idealista": from_idealista, "fotocasa": from_fotocasa, "pisos.com": from_pisoscom,
           "enalquiler": from_enalquiler, "spotahome": from_spotahome}
PRIORIDAD = list(PARSERS)  # si un piso sale en varios portales, se muestra la ficha del primero


def same_flat(a, b):
    if a["precio"] != b["precio"] or not a["lat"] or not b["lat"]:
        return False
    if a["m2"] and b["m2"] and abs(a["m2"] - b["m2"]) > 3:
        return False
    return haversine((a["lat"], a["lon"]), (b["lat"], b["lon"])) < 150


def main(paths):
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    listings, portales, fechas = [], [], []
    for p in paths:
        raw = json.loads(Path(p).read_text())
        n_before = len(listings)
        listings += [l for l in PARSERS[raw["portal"]](raw, cache)
                     if l["precio"] and l["precio"] <= 1500 and (l["minutos"] is None or l["minutos"] <= MAX_MIN)]
        print(f"{p}: {len(listings) - n_before} anuncios ≤1.500 € y ≤{MAX_MIN} min")
        portales.append(raw["portal"]); fechas.append(raw["fecha"])
    # deduplicar: mismo precio, m² ±3 y <150 m → mismo piso en otro portal
    listings.sort(key=lambda l: PRIORIDAD.index(l["portal"]))
    uniq = []
    for l in listings:
        dup = next((u for u in uniq if u["portal"] != l["portal"] and same_flat(u, l)), None)
        if dup:
            dup["tambien_en"].append({"portal": l["portal"], "url": l["url"]})
            for k in ("planta", "planta_num", "exterior", "ascensor", "calle"):
                if dup.get(k) is None and l.get(k) is not None:
                    dup[k] = l[k]
            if len(dup["fotos"]) < len(l["fotos"]):
                dup["fotos"] = l["fotos"]
        else:
            uniq.append(l)
    CACHE.write_text(json.dumps(cache))
    portales = [p for p in PRIORIDAD if p in portales]
    (ROOT / "data" / "listings.json").write_text(json.dumps(
        {"comprobado": min(fechas), "portales": portales, "listings": uniq}, ensure_ascii=False, indent=1))
    print(f"→ data/listings.json: {len(uniq)} pisos únicos ({len(listings) - len(uniq)} duplicados entre portales)")


if __name__ == "__main__":
    main(sys.argv[1:])
