// Pisos.com (también cubre Indomio: comparte los mismos anuncios).
// Uso: abre https://www.pisos.com, consola (Cmd+Opt+J), pega y Enter. Descarga raw_pisoscom.json.
(async () => {
  const GYM = [40.420636, -3.6743], RADIO = 1700;
  const hav = (a, b) => { const R = 6371000, r = x => x * Math.PI / 180, dp = r(b[0] - a[0]), dl = r(b[1] - a[1]);
    const h = Math.sin(dp / 2) ** 2 + Math.cos(r(a[0])) * Math.cos(r(b[0])) * Math.sin(dl / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(h)); };
  const parse = t => new DOMParser().parseFromString(t, 'text/html');
  const num = s => +((s || '').match(/[\d.]+/) || ['0'])[0].replace(/\./g, '');
  const links = new Set(), items = [];
  for (const z of ['madrid_capital_retiro', 'madrid_capital_salamanca']) {
    for (let p = 1; p <= 15; p++) {
      const d = parse(await (await fetch(`/alquiler/pisos-${z}/hasta-1500/${p > 1 ? p + '/' : ''}`)).text());
      const cards = [...d.querySelectorAll('.ad-preview[data-lnk-href]')], before = links.size;
      cards.forEach(c => links.add(c.dataset.lnkHref)); console.log(z, p, cards.length);
      if (links.size === before || cards.length < 20) break;
      await new Promise(r => setTimeout(r, 800));
    }
  }
  for (const l of links) {
    try {
      const r = await fetch(l); const h = await r.text(); const d = parse(h);
      const m = h.match(/latitude=(-?[\d.]+)&amp;longitude=(-?[\d.]+)[^"]*?showMarker=(\w+)[^"]*?showCircle=(\w+)/);
      if (!m || hav(GYM, [+m[1], +m[2]]) > RADIO) continue;
      const precio = d.querySelector('.price__value, .price')?.textContent.trim(); if (num(precio) > 1500) continue;
      items.push({ url: 'https://www.pisos.com' + l, status: r.status, lat: +m[1], lon: +m[2], marker: m[3], circle: m[4],
        titulo: d.querySelector('h1')?.textContent.replace(/\s+/g, ' ').trim(),
        sub: d.querySelector('.details__block p, .details__header p, h1 + p')?.textContent.replace(/\s+/g, ' ').trim().slice(0, 120),
        precio, feat: [...new Set([...d.querySelectorAll('.features__feature, .features-summary li')].map(x => x.textContent.replace(/\s+/g, ' ').trim()))],
        temp: /Alquiler de temporada/i.test(h),
        fotos: [...new Set((h.match(/https:\/\/fotos\.imghs\.net\/(?:fchm-wp|fch-wp)\/[^"' ]+?\.jpg/g) || []).map(u => u.replace('/fchm-wp/', '/fch-wp/')))].slice(0, 15),
        desc: d.querySelector('.description__content, .description')?.textContent.replace(/\s+/g, ' ').trim().slice(0, 300) });
    } catch (e) { console.warn(l, e); }
    console.log(`ficha ${items.length}`);
    await new Promise(r => setTimeout(r, 700));
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify({ portal: 'pisos.com', fecha: new Date().toISOString(), items })], { type: 'application/json' }));
  a.download = 'raw_pisoscom.json'; a.click();
})();
