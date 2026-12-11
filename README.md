# Pisos a ≤15 min del gimnasio (Retiro, Madrid)

Web estática (GitHub Pages) que carga `data/listings.json` al abrirse y muestra los anuncios
en un mapa con filtros. Gimnasio: CrossTraining 645 Retiro, C/ Fernán González 41
(40.420636, -3.674300 según Nominatim).

## Actualizar los anuncios
Los portales bloquean servidores, así que la extracción se hace desde un navegador normal:

1. Abre https://www.idealista.com, abre la consola (Cmd+Opt+J), pega `scripts/actualizar_idealista.js`.
   Tarda ~3 min y descarga `raw_idealista.json`.
2. `python3 scripts/build.py ~/Downloads/raw_idealista.json`
   - descarta anuncios cuya ficha ya no existe,
   - calcula minutos a pie con OSRM (perfil foot, 80 m/min; caché en `data/walk_cache.json`),
   - deduplica por precio + m² + calle.
3. `git commit -am "Actualizar anuncios" && git push`

Cada actualización sustituye la lista entera: un anuncio retirado del portal desaparece de la web.
