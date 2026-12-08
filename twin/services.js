/* EcoTrace Live Twin — external services: settings, PIN geocoding, road routing. */
(function (root) {
  'use strict';
  const LS_KEY = 'ecotrace-twin-settings';
  const CACHE_KEY = 'ecotrace-twin-cache-v1';

  // ------------------------------------------------------------------ settings (config.js overridden by Settings panel)
  function loadSettings() {
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem(LS_KEY) || '{}'); } catch (e) { saved = {}; }
    return Object.assign({}, root.ECOTRACE_CONFIG || {}, saved);
  }
  function saveSettings(partial) {
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem(LS_KEY) || '{}'); } catch (e) { saved = {}; }
    Object.assign(saved, partial);
    localStorage.setItem(LS_KEY, JSON.stringify(saved));
  }
  const has = t => typeof t === 'string' && t.trim().length > 10;

  // ------------------------------------------------------------------ cache
  let cache = {};
  try { cache = JSON.parse(localStorage.getItem(CACHE_KEY) || '{}'); } catch (e) { cache = {}; }
  const persist = () => { try { localStorage.setItem(CACHE_KEY, JSON.stringify(cache)); } catch (e) { /* quota */ } };
  const routeCache = {};
  function clearCache() { cache = {}; persist(); for (const k in routeCache) delete routeCache[k]; }

  // ------------------------------------------------------------------ throttle (one request per interval per host)
  const queues = {};
  function throttled(host, intervalMs, fn) {
    const q = queues[host] || (queues[host] = { last: 0, chain: Promise.resolve() });
    const run = q.chain.then(async () => {
      const wait = Math.max(0, q.last + intervalMs - Date.now());
      if (wait) await new Promise(r => setTimeout(r, wait));
      q.last = Date.now();
      return fn();
    });
    q.chain = run.catch(() => {});
    return run;
  }
  async function getJSON(url) {
    const r = await fetch(url, { headers: { Accept: 'application/json' } });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }

  // ------------------------------------------------------------------ geocoding PIN codes
  function geocoderName(s) {
    if (s.geocoder === 'off') return 'off';
    if (s.geocoder === 'mapbox' || (s.geocoder === 'auto' && has(s.MAPBOX_TOKEN))) return 'mapbox';
    return 'nominatim';
  }
  async function geocodePin(pin, s) {
    const which = geocoderName(s);
    const key = `geo:${which}:${s.country}:${pin}`;
    if (cache[key]) return Object.assign({ cached: true }, cache[key]);
    let res = null;
    if (which === 'mapbox') {
      const u = `https://api.mapbox.com/search/geocode/v6/forward?q=${encodeURIComponent(pin)}&country=${s.country}&types=postcode&limit=1&access_token=${encodeURIComponent(s.MAPBOX_TOKEN)}`;
      const j = await throttled('mapbox-geo', 120, () => getJSON(u));
      const f = j.features && j.features[0];
      if (f) res = { lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1], label: (f.properties && (f.properties.full_address || f.properties.place_formatted)) || pin, source: 'Mapbox' };
    } else if (which === 'nominatim') {
      const u = `https://nominatim.openstreetmap.org/search?postalcode=${encodeURIComponent(pin)}&countrycodes=${s.country}&format=jsonv2&limit=1`;
      const j = await throttled('nominatim', 1100, () => getJSON(u));
      if (j && j[0]) res = { lon: +j[0].lon, lat: +j[0].lat, label: j[0].display_name || pin, source: 'OpenStreetMap Nominatim' };
    }
    if (res) { cache[key] = res; persist(); }
    return res;
  }

  /**
   * Geocode every PIN in the survey; keep those within clusterRadiusKm of the most-responded PIN.
   * Returns { anchors:[{pin,lon,lat,weight,label,source}], excluded:[{pin,reason}], provider }
   */
  async function resolveAnchors(pins, s, onProgress) {
    if (s.manualAnchors && s.manualAnchors.length) {
      return { anchors: s.manualAnchors.map(a => Object.assign({ weight: (pins.find(p => p.pin === a.pin) || {}).count || 1, source: 'manual' }, a)), excluded: [], provider: 'manual' };
    }
    const provider = geocoderName(s);
    if (provider === 'off') return { anchors: [], excluded: pins.map(p => ({ pin: p.pin, reason: 'geocoding off' })), provider };
    const found = [], excluded = [];
    for (let i = 0; i < pins.length; i++) {
      const p = pins[i];
      if (onProgress) onProgress(i, pins.length, p.pin);
      try {
        const g = await geocodePin(p.pin, s);
        if (g) found.push(Object.assign({ pin: p.pin, weight: p.count }, g));
        else excluded.push({ pin: p.pin, reason: 'not found by geocoder' });
      } catch (e) {
        excluded.push({ pin: p.pin, reason: 'geocoder error: ' + e.message });
      }
    }
    if (!found.length) return { anchors: [], excluded, provider };
    const main = found.slice().sort((a, b) => b.weight - a.weight)[0];
    const kmBetween = (a, b) => {
      const kx = 111.32 * Math.cos(a.lat * Math.PI / 180);
      return Math.hypot((a.lon - b.lon) * kx, (a.lat - b.lat) * 110.574);
    };
    const anchors = [];
    for (const f of found) {
      const d = kmBetween(main, f);
      if (d <= s.clusterRadiusKm) anchors.push(f);
      else excluded.push({ pin: f.pin, reason: `${Math.round(d)} km from main cluster (limit ${s.clusterRadiusKm} km)` });
    }
    return { anchors, excluded, provider };
  }

  // ------------------------------------------------------------------ routing
  function routerName(s) {
    if (s.routing === 'straight') return 'straight';
    if (s.routing === 'mapbox' || (s.routing === 'auto' && has(s.MAPBOX_TOKEN))) return 'mapbox';
    return 'osrm';
  }
  const round = c => c.map(p => [+p[0].toFixed(5), +p[1].toFixed(5)]);
  /** Returns a router(coords) -> Promise<{path, legsKm, source}> or null for straight-line mode. */
  function makeRouter(s, onStatus) {
    const which = routerName(s);
    if (which === 'straight') return null;
    let failures = 0;
    return function (coords) {
      coords = round(coords);
      if (which === 'mapbox' && coords.length > 25) return null;          // Directions API waypoint limit
      if (failures >= 3) return null;                                    // give up after repeated failures
      const key = `route:${which}:${coords.map(c => c.join(',')).join(';')}`;
      if (routeCache[key]) return Promise.resolve(routeCache[key]);
      const path = coords.map(c => c.join(',')).join(';');
      const url = which === 'mapbox'
        ? `https://api.mapbox.com/directions/v5/mapbox/driving/${path}?geometries=geojson&overview=full&access_token=${encodeURIComponent(s.MAPBOX_TOKEN)}`
        : `https://router.project-osrm.org/route/v1/driving/${path}?geometries=geojson&overview=full`;
      const host = which === 'mapbox' ? 'mapbox-route' : 'osrm';
      if (onStatus) onStatus('routing');
      return throttled(host, which === 'mapbox' ? 150 : 1100, () => getJSON(url)).then(j => {
        const r = j.routes && j.routes[0];
        if (!r) throw new Error(j.code || 'no route');
        const out = { path: r.geometry.coordinates, legsKm: r.legs.map(l => l.distance / 1000),
          source: which === 'mapbox' ? 'Mapbox road route' : 'OSRM road route' };
        routeCache[key] = out; failures = 0;
        if (onStatus) onStatus('ok');
        return out;
      }).catch(err => {
        failures++;
        if (onStatus) onStatus('error', err.message, failures >= 3);
        throw err;
      });
    };
  }

  root.TwinServices = { loadSettings, saveSettings, resolveAnchors, makeRouter, geocoderName, routerName, has, clearCache };
})(window);
