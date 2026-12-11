// Spotahome (alquiler por meses). Uso: abre https://www.spotahome.com/es/s/madrid, consola (Cmd+Opt+J),
// pega y Enter. Tarda ~15 min (revisa las fichas ≤1.500 € de todo Madrid). Descarga raw_spotahome.json.
(async () => {
  const GYM = [40.420636, -3.6743], RADIO = 1700;
  const hav = (a, b) => { const R = 6371000, r = x => x * Math.PI / 180, dp = r(b[0] - a[0]), dl = r(b[1] - a[1]);
    const h = Math.sin(dp / 2) ** 2 + Math.cos(r(a[0])) * Math.cos(r(b[0])) * Math.sin(dl / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(h)); };
  const parse = t => new DOMParser().parseFromString(t, 'text/html');
  const cand = new Map(), items = [];
  for (const b of [1, 2]) {
    for (let p = 1; p <= 40; p++) {
      const r = await fetch(`/es/s/madrid/for-rent:apartments/bedrooms:${b}${p > 1 ? '/page:' + p : ''}`); if (!r.ok) break;
      const as = [...parse(await r.text()).querySelectorAll('a[href*="/for-rent:apartments/"]')].filter(a => /\/\d+$/.test(a.getAttribute('href')));
      let n = 0;
      for (const a of as) {
        const id = a.getAttribute('href').match(/(\d+)$/)[1]; let el = a;
        for (let k = 0; k < 6 && el && !/€/.test(el.textContent); k++) el = el.parentElement;
        const precio = el ? +((el.textContent.match(/(\d[\d.]*)\s?€/) || [])[1] || '0').replace(/\./g, '') : 0;
        if (!cand.has(id)) { n++; cand.set(id, { hab: b, precio }); }
      }
      console.log(b, p, n); if (!n) break;
      await new Promise(r => setTimeout(r, 700));
    }
  }
  for (const [id, c] of [...cand].filter(([, c]) => c.precio > 0 && c.precio <= 1500)) {
    try {
      const h = await (await fetch('/es/madrid/for-rent:apartments/' + id)).text(); const d = parse(h);
      let geo = null, name = '', addr = '', m2 = null;
      const walk = o => { if (!o || typeof o !== 'object') return; if (o.geo?.latitude && !geo) { geo = o.geo; name = o.name || ''; addr = o.address?.streetAddress || ''; m2 = o.floorSize?.value || null; } for (const k in o) walk(o[k]); };
      d.querySelectorAll('script[type="application/ld+json"]').forEach(s => { try { walk(JSON.parse(s.textContent)); } catch (e) {} });
      if (!geo || hav(GYM, [geo.latitude, geo.longitude]) > RADIO) continue;
      items.push({ id, url: 'https://www.spotahome.com/es/madrid/for-rent:apartments/' + id, ...c, lat: geo.latitude, lon: geo.longitude, name, addr,
        m2: m2 || +((h.match(/(\d+)\s?m²/) || [])[1] || 0),
        fotos: [...new Set((h.match(/https:\/\/photos\.spotahome\.com\/[a-z_0-9]+\/[0-9a-f]{40,}\.(?:webp|jpg)/g) || []).map(u => u.split('/').pop()))].slice(0, 15),
        txt: d.body.textContent.replace(/\s+/g, ' ').match(/(planta[^.]{0,40}|bajo[^.]{0,30}|exterior|interior)/gi)?.slice(0, 6) });
    } catch (e) { console.warn(id, e); }
    await new Promise(r => setTimeout(r, 700));
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify({ portal: 'spotahome', fecha: new Date().toISOString(), items })], { type: 'application/json' }));
  a.download = 'raw_spotahome.json'; a.click();
})();
