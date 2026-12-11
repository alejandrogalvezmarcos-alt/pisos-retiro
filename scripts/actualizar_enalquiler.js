// Enalquiler. Uso: abre https://www.enalquiler.com, consola (Cmd+Opt+J), pega y Enter. Descarga raw_enalquiler.json.
(async () => {
  const GYM = [40.420636, -3.6743], RADIO = 1700, dec = new TextDecoder('windows-1252');
  const hav = (a, b) => { const R = 6371000, r = x => x * Math.PI / 180, dp = r(b[0] - a[0]), dl = r(b[1] - a[1]);
    const h = Math.sin(dp / 2) ** 2 + Math.cos(r(a[0])) * Math.cos(r(b[0])) * Math.sin(dl / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(h)); };
  const get = async u => { const r = await fetch(u); return [r, dec.decode(await r.arrayBuffer())]; };
  const parse = t => new DOMParser().parseFromString(t, 'text/html');
  const cand = new Map(), items = [];
  for (const z of ['alquiler-pisos-retiro_2_27745_30', 'alquiler-pisos-salamanca-madrid_2_27745_30']) {
    for (let p = 1; p <= 60; p++) {
      const [, h] = await get(`/alquilar/${z}${p > 1 ? '/' + p : '.html'}`);
      const cards = [...parse(h).querySelectorAll('.propertyCard')]; console.log(z, p, cards.length); if (!cards.length) break;
      for (const c of cards) {
        const a = c.querySelector('a[href*="/alquiler_"]'); if (!a) continue; const t = c.textContent.replace(/\s+/g, ' ');
        const precio = +((t.match(/([\d.]+)\s?€/) || [])[1] || '0').replace(/\./g, ''), hab = +((t.match(/(\d+)\s?Hab/i) || [])[1] || -1);
        if (precio > 0 && precio <= 1500 && hab >= 1) cand.set(a.href, { precio, hab, m2: +((t.match(/(\d+)\s?m2/) || [])[1] || 0) });
      }
      await new Promise(r => setTimeout(r, 600));
    }
  }
  for (const [u, c] of cand) {
    try {
      const [r, h] = await get(u); const d = parse(h); const id = u.match(/_(\d+)\.html/)[1];
      const m = h.match(/map-latitude="([\d.\-]+)"\s*map-longitude=\s*"([\d.\-]+)"/);
      if (!m || hav(GYM, [+m[1], +m[2]]) > RADIO) continue;
      items.push({ url: u, status: r.status, ...c, lat: +m[1], lon: +m[2], titulo: d.querySelector('h1')?.textContent.trim(),
        fotos: [...new Set((h.match(new RegExp('https?:[^"\' )]*?/' + id + '-\\d+_(?:\\{width\\}|or)\\.jpg', 'g')) || []).map(x => x.replace('{width}', 'or')))].slice(0, 15),
        desc: (d.querySelector('.description, #description, [class*=escripcion]')?.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 600) });
    } catch (e) { console.warn(u, e); }
    await new Promise(r => setTimeout(r, 600));
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify({ portal: 'enalquiler', fecha: new Date().toISOString(), items })], { type: 'application/json' }));
  a.download = 'raw_enalquiler.json'; a.click();
})();
