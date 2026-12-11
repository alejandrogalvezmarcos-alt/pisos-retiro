// Actualiza los anuncios de Idealista.
// Uso: abre https://www.idealista.com en tu navegador, abre la consola (Cmd+Opt+J),
// pega este script y pulsa Enter. Tarda ~3 min y descarga "raw_idealista.json".
// Después: python3 scripts/build.py raw_idealista.json  → regenera data/listings.json
(async () => {
  const BARRIOS = ['retiro/ibiza', 'retiro/nino-jesus', 'retiro/estrella', 'retiro/pacifico', 'retiro/adelfas',
    'barrio-de-salamanca/goya', 'barrio-de-salamanca/fuente-del-berro', 'barrio-de-salamanca/guindalera', 'barrio-de-salamanca/lista'];
  const FILTRO = 'con-precio-hasta_1500,de-un-dormitorio,de-dos-dormitorios';
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const parse = t => new DOMParser().parseFromString(t, 'text/html');
  const out = [];
  for (const b of BARRIOS) {
    for (let p = 1; p <= 10; p++) {
      const r = await fetch(`/alquiler-viviendas/madrid/${b}/${FILTRO}/${p > 1 ? 'pagina-' + p + '.htm' : ''}`);
      if (p > 1 && !r.url.includes('pagina-' + p)) break;
      const arts = [...parse(await r.text()).querySelectorAll('article.item')];
      console.log(b, 'pág', p, arts.length);
      if (!arts.length) break;
      for (const a of arts) {
        const l = a.querySelector('a.item-link'); if (!l) continue;
        out.push({
          barrioSlug: b, id: a.dataset.elementId || l.getAttribute('href').match(/\d+/)[0], href: l.getAttribute('href'),
          titulo: l.textContent.trim(), precio: a.querySelector('.item-price')?.textContent.trim(),
          det: [...a.querySelectorAll('.item-detail')].map(x => x.textContent.trim()),
          tags: [...a.querySelectorAll('.listing-tags')].map(x => x.textContent.trim()),
          desc: a.querySelector('.item-description')?.textContent.trim().slice(0, 300)
        });
      }
      await sleep(800);
    }
  }
  const det = {};
  for (const [n, o] of out.entries()) {
    try {
      const r = await fetch(o.href); const t = await r.text(); const d = parse(t);
      const m = t.match(/center=(-?[\d.]+)%2C(-?[\d.]+)/);
      det[o.id] = {
        status: r.status, finalUrl: r.url, lat: m ? +m[1] : null, lon: m ? +m[2] : null,
        fotos: [...new Set(t.match(/https:\/\/img\d?\.idealista\.com\/blur\/WEB_DETAIL[^"'\s\\)]+?\.(?:jpg|webp)/g) || [])],
        titulo: d.querySelector('.main-info__title-main')?.textContent.trim(),
        calle: [...d.querySelectorAll('#headerMap li')].map(x => x.textContent.trim()).join(' | '),
        feat: [...d.querySelectorAll('.details-property_features li, .details-property-feature-one li, .details-property-feature-two li')].map(x => x.textContent.trim()),
        comentario: d.querySelector('.comment')?.textContent.trim().slice(0, 1500),
        temporada: /alquiler de temporada/i.test(t)
      };
    } catch (e) { det[o.id] = { err: String(e) }; }
    console.log(`ficha ${n + 1}/${out.length}`);
    await sleep(900);
  }
  const blob = new Blob([JSON.stringify({ portal: 'idealista', fecha: new Date().toISOString(), list: out, det })], { type: 'application/json' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'raw_idealista.json'; a.click();
})();
