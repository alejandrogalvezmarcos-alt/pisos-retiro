// Fotocasa (también cubre Habitaclia: en Madrid muestra los mismos anuncios).
// Uso: abre https://www.fotocasa.es, consola (Cmd+Opt+J), pega y Enter. Descarga raw_fotocasa.json.
(async () => {
  const GYM = [40.420636, -3.6743], RADIO = 1700;
  const hav = (a, b) => { const R = 6371000, r = x => x * Math.PI / 180, dp = r(b[0] - a[0]), dl = r(b[1] - a[1]);
    const h = Math.sin(dp / 2) ** 2 + Math.cos(r(a[0])) * Math.cos(r(b[0])) * Math.sin(dl / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(h)); };
  const fl = (e, k) => (e.features.find(f => f.key === k) || {}).value;
  const items = [], seen = new Set();
  for (const dist of ['retiro', 'barrio-de-salamanca']) {
    for (let p = 1; p <= 40; p++) {
      const h = await (await fetch(`/es/alquiler/viviendas/madrid-capital/${dist}/l${p > 1 ? '/' + p : ''}?maxPrice=1500`)).text();
      const m = h.match(/<script[^>]*>(\{"__IMAGES_TO_PRELOAD__"[\s\S]*?)<\/script>/); if (!m) break;
      const R = JSON.parse(m[1]).initialSearch.result.realEstates || []; console.log(dist, p, R.length); if (!R.length) break;
      for (const e of R) {
        const c = e.coordinates || {}; if (!c.latitude || seen.has(e.id) || e.rawPrice > 1500 || hav(GYM, [c.latitude, c.longitude]) > RADIO) continue;
        seen.add(e.id);
        items.push({ id: String(e.id), url: 'https://www.fotocasa.es' + e.detail['es-ES'], precio: e.rawPrice, hab: fl(e, 'rooms'), m2: fl(e, 'surface'),
          floor: fl(e, 'floor'), ext: (e.dynamicFeatures || []).includes('IS_EXTERIOR'), asc: e.features.some(f => f.key === 'elevator'),
          garaje: e.features.some(f => /garage|parking/.test(f.key)), temp: e.isTemporaryRental, acc: e.accuracy,
          lat: c.latitude, lon: c.longitude, barrio: e.address?.neighborhood,
          fotos: (e.multimedia || []).filter(x => x.type === 'image').map(x => x.src.replace('rule=original', 'rule=web_948x542')).slice(0, 15),
          desc: (e.description || '').slice(0, 400) });
      }
      await new Promise(r => setTimeout(r, 900));
    }
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify({ portal: 'fotocasa', fecha: new Date().toISOString(), items })], { type: 'application/json' }));
  a.download = 'raw_fotocasa.json'; a.click();
})();
