# Pisos a ≤15 min del gimnasio (Retiro, Madrid)

Web estática (GitHub Pages) que carga `data/listings.json` al abrirse y muestra los anuncios
en un mapa con filtros. Gimnasio: CrossTraining 645 Retiro, C/ Fernán González 41
(40.420636, -3.674300 según Nominatim).

## Portales

| Portal | Estado | Nota |
|---|---|---|
| Idealista | ✅ | coordenadas exactas de la ficha |
| Fotocasa | ✅ | muchas coordenadas aproximadas; a menudo sin planta |
| Habitaclia | ✅ vía Fotocasa | en Madrid publica exactamente los mismos anuncios que Fotocasa |
| Pisos.com | ✅ | |
| Indomio | ✅ vía Pisos.com | mismos anuncios y fotos que Pisos.com |
| Enalquiler | ✅ | |
| Spotahome | ✅ | alquiler por meses; se marca como temporada |
| Milanuncios | ❌ | exige aceptar sus cookies o iniciar sesión |
| Yaencontre | ❌ | bloquea navegadores automatizados ("Access is temporarily restricted") |
| Trovit | ❌ | bloquea navegadores automatizados; además solo agrega otros portales |

## Actualizar los anuncios
Los portales bloquean servidores, así que la extracción se hace desde un navegador normal:

1. Abre cada portal, consola (Cmd+Opt+J) y pega su script de `scripts/actualizar_<portal>.js`.
   Cada uno descarga `raw_<portal>.json`.
2. `python3 scripts/build.py ~/Downloads/raw_idealista.json ~/Downloads/raw_fotocasa.json ~/Downloads/raw_pisoscom.json ~/Downloads/raw_enalquiler.json ~/Downloads/raw_spotahome.json`
   - se queda con los ≤1.500 € a ≤25 min (la web filtra a 15 por defecto),
   - calcula minutos a pie con OSRM (perfil foot, 80 m/min; caché en `data/walk_cache.json`),
   - junta el mismo piso publicado en varios portales (mismo precio, m² ±3, <150 m) y enlaza todos.
3. `git commit -am "Actualizar anuncios" && git push`

Cada actualización sustituye la lista entera: un anuncio retirado del portal desaparece de la web.
