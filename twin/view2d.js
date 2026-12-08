/* EcoTrace Live Twin — 2D view (MapLibre GL; Mapbox raster basemap when a token is present). */
(function (root) {
  'use strict';
  const C = root.TWIN_COLORS;

  function styleFor(s) {
    const useMapbox = s.basemap === 'mapbox' || (s.basemap === 'auto' && root.TwinServices.has(s.MAPBOX_TOKEN));
    if (!useMapbox) return { style: 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json', name: 'CARTO dark-matter' };
    return {
      name: 'Mapbox dark-v11',
      style: {
        version: 8,
        sources: { mb: { type: 'raster', tileSize: 512,
          tiles: [`https://api.mapbox.com/styles/v1/mapbox/dark-v11/tiles/512/{z}/{x}/{y}@2x?access_token=${encodeURIComponent(s.MAPBOX_TOKEN)}`],
          attribution: '© <a href="https://www.mapbox.com/about/maps/">Mapbox</a> © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' } },
        layers: [{ id: 'mb', type: 'raster', source: 'mb' }],
      },
    };
  }

  const STATE_COLOR = ['match', ['get', 'state'],
    'collected-door', C.door, 'collected-drop', C.drop,
    'queued', C.pending, 'assigned', C.pending, 'travelling', C.pending,
    'idle', C.idle, 'none', C.none, 'rgba(0,0,0,0)'];

  // Illustrative building height (no height data in the footprint dataset): 1–3 floors, larger footprints up to 4.
  const floorsFor = (i, area) => 1 + ((i * 2654435761) >>> 0) % (area > 1200 ? 4 : 3);

  const TRUCK_SVG = '<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><path d="M8 2h8a2 2 0 0 1 2 2v15a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z" fill="#fff" stroke="#0b0b0b" stroke-width="1.2"/><rect x="7.5" y="3" width="9" height="5" rx="1.2" fill="COLOR"/><rect x="7.5" y="9.5" width="9" height="10" rx="1" fill="COLOR" opacity=".35"/></svg>';

  class View2D {
    constructor(container, settings, cb, opts) {
      this.cb = cb; this.kind = '2d'; this.opts = opts || {};
      const st = styleFor(settings);
      this.basemapName = st.name;
      this.map = new maplibregl.Map({ container, style: st.style, center: [78.9, 22.5], zoom: 4, attributionControl: { compact: true }, maxPitch: 70 });
      if (!this.opts.compact) {
        this.map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right');
        this.map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-right');
      }
      this.centreMarkers = new Map(); this.vanMarkers = new Map(); this.realMarkers = new Map(); this.gpsMarkers = new Map();
      this.ready = new Promise(res => this.map.on('load', () => { this.setupLayers(); res(); }));
      this.map.on('click', e => {
        if (this.cb.onMapClick && this.cb.onMapClick(e.lngLat.lng, e.lngLat.lat, this)) return;
        const f = this.map.queryRenderedFeatures(e.point, { layers: ['hh-dots'] })[0];
        if (f) this.cb.onHousehold(f.properties.id, e.lngLat, this);
      });
      this.map.on('mouseenter', 'hh-dots', () => { this.map.getCanvas().style.cursor = 'pointer'; });
      this.map.on('mouseleave', 'hh-dots', () => { this.map.getCanvas().style.cursor = ''; });
    }

    setupLayers() {
      const m = this.map, empty = { type: 'FeatureCollection', features: [] };
      ['night', 'bld', 'hh', 'routes', 'trails', 'drops', 'pulses'].forEach(id => m.addSource(id, { type: 'geojson', data: empty }));
      m.getSource('night').setData({ type: 'Feature', geometry: { type: 'Polygon', coordinates: [[[-180, -85], [180, -85], [180, 85], [-180, 85], [-180, -85]]] } });
      m.addLayer({ id: 'night', type: 'fill', source: 'night', paint: { 'fill-color': '#000814', 'fill-opacity': 0 } });
      m.addLayer({ id: 'bld-flat', type: 'fill', source: 'bld', maxzoom: 14,
        paint: { 'fill-color': '#2b3038', 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 11, 0, 13, 0.6] } });
      m.addLayer({ id: 'bld-3d', type: 'fill-extrusion', source: 'bld', minzoom: 13.5,
        paint: { 'fill-extrusion-color': ['case', ['get', 'hh'], '#3a4250', '#2a2e35'], 'fill-extrusion-height': ['get', 'h'],
          'fill-extrusion-opacity': 0.88, 'fill-extrusion-vertical-gradient': true } });
      m.addLayer({ id: 'hh-heat', type: 'heatmap', source: 'hh', maxzoom: 15,
        filter: ['in', ['get', 'state'], ['literal', ['idle', 'queued', 'blocked', 'cancelled']]],
        layout: { visibility: 'none' },
        paint: { 'heatmap-weight': ['/', ['get', 'devices'], 14], 'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 10, 12, 14, 30],
          'heatmap-intensity': 0.5, 'heatmap-opacity': 0.6,
          'heatmap-color': ['interpolate', ['linear'], ['heatmap-density'], 0, 'rgba(0,0,0,0)', 0.2, '#0f4a96', 0.45, '#2370cd', 0.7, '#519ced', 1, '#cce3fd'] } });
      m.addLayer({ id: 'hh-dots', type: 'circle', source: 'hh',
        paint: {
          'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, ['match', ['get', 'state'], 'none', 1, ['queued', 'assigned', 'travelling'], 3, 2],
            15, ['match', ['get', 'state'], 'none', 2.5, ['queued', 'assigned', 'travelling'], 7, 5]],
          'circle-color': STATE_COLOR, 'circle-stroke-color': C.unmet,
          'circle-stroke-width': ['match', ['get', 'state'], ['blocked', 'cancelled'], 1.3, 0],
          'circle-pitch-alignment': 'viewport', 'circle-pitch-scale': 'viewport',
        } });
      m.addLayer({ id: 'trails', type: 'line', source: 'trails', layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': '#ffffff', 'line-width': 3, 'line-opacity': 0.35, 'line-blur': 1 } });
      m.addLayer({ id: 'routes-glow', type: 'line', source: 'routes', layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': C.door, 'line-width': 8, 'line-opacity': 0.18 } });
      m.addLayer({ id: 'routes', type: 'line', source: 'routes', layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': C.door, 'line-width': 2.5, 'line-opacity': 0.9, 'line-dasharray': [2, 1] } });
      m.addLayer({ id: 'drops', type: 'circle', source: 'drops',
        paint: { 'circle-radius': 3.5, 'circle-color': C.drop, 'circle-stroke-color': '#0b0b0b', 'circle-stroke-width': 1 } });
      m.addLayer({ id: 'pulses', type: 'circle', source: 'pulses',
        paint: { 'circle-radius': ['+', 4, ['*', 22, ['get', 'age']]], 'circle-color': 'rgba(0,0,0,0)',
          'circle-stroke-color': ['get', 'color'], 'circle-stroke-width': 2, 'circle-stroke-opacity': ['-', 1, ['get', 'age']] } });
    }

    // Building footprints (Microsoft) drawn as squares of equal area; heights illustrative.
    setBuildings(B, households) {
      if (!B) return;
      const used = new Set((households || []).map(h => h.buildingIdx).filter(i => i >= 0));
      const feats = new Array(B.lon.length);
      for (let i = 0; i < B.lon.length; i++) {
        const half = Math.sqrt(Math.max(B.area[i], 20)) / 2;
        const dLat = half / 110574, dLon = half / (111320 * Math.cos(B.lat[i] * Math.PI / 180));
        const x = B.lon[i], y = B.lat[i];
        feats[i] = { type: 'Feature', properties: { h: floorsFor(i, B.area[i]) * 3.2, hh: used.has(i) },
          geometry: { type: 'Polygon', coordinates: [[[x - dLon, y - dLat], [x + dLon, y - dLat], [x + dLon, y + dLat], [x - dLon, y + dLat], [x - dLon, y - dLat]]] } };
      }
      this.ready.then(() => this.map.getSource('bld').setData({ type: 'FeatureCollection', features: feats }));
    }

    fit(anchors) {
      if (!anchors.length) return;
      const b = new maplibregl.LngLatBounds();
      anchors.forEach(a => b.extend([a.lon, a.lat]));
      this.map.fitBounds(b, { padding: this.opts.compact ? 40 : 120, maxZoom: 13, duration: 1500, pitch: 40 });
    }
    flyTo(lon, lat) { this.map.flyTo({ center: [lon, lat], zoom: 16, pitch: 55, duration: 1200 }); }
    setHeatmap(on) { this.ready.then(() => this.map.setLayoutProperty('hh-heat', 'visibility', on ? 'visible' : 'none')); }
    syncCamera(other) {
      if (this._syncing) return;
      other._syncing = true;
      other.map.jumpTo({ center: this.map.getCenter(), zoom: this.map.getZoom(), bearing: this.map.getBearing(), pitch: this.map.getPitch() });
      other._syncing = false;
    }

    setHouseholds(hh) { this.hhRef = hh; this.refreshStates(); }
    refreshStates() {
      if (!this.hhRef || !this.map.getSource('hh')) return;
      this.map.getSource('hh').setData({ type: 'FeatureCollection', features: this.hhRef.filter(h => !h.real).map(h => ({
        type: 'Feature', geometry: { type: 'Point', coordinates: [h.lon, h.lat] },
        properties: { id: h.id, state: h.state, devices: h.devices.length } })) });
      // real bookings: distinct star markers
      for (const h of this.hhRef) {
        if (!h.real) continue;
        let mk = this.realMarkers.get(h.id);
        if (!mk) {
          const el = document.createElement('button'); el.className = 'mk-real'; el.type = 'button';
          el.title = `Real booking ${h.bookingId}`;
          el.textContent = '★';
          el.addEventListener('click', ev => { ev.stopPropagation(); this.cb.onHousehold(h.id, { lng: h.lon, lat: h.lat }, this); });
          mk = new maplibregl.Marker({ element: el }).setLngLat([h.lon, h.lat]).addTo(this.map);
          this.realMarkers.set(h.id, mk);
        }
        mk.getElement().dataset.state = h.state;
      }
    }

    setCentres(centres) {
      for (const [id, mk] of this.centreMarkers) if (!centres.find(c => c.id === id)) { mk.remove(); this.centreMarkers.delete(id); }
      for (const c of centres) {
        let mk = this.centreMarkers.get(c.id);
        if (!mk) {
          const el = document.createElement('div'); el.className = 'mk-centre';
          const num = document.createElement('b'); num.textContent = 'C' + c.id; el.appendChild(num);
          const sub = document.createElement('span'); el.appendChild(sub);
          el.title = 'Drop-off centre — drag to move, right-click to remove';
          el.addEventListener('contextmenu', ev => { ev.preventDefault(); this.cb.onCentreRemove(c.id, this); });
          mk = new maplibregl.Marker({ element: el, draggable: true }).setLngLat([c.lon, c.lat]).addTo(this.map);
          mk.on('dragend', () => { const p = mk.getLngLat(); this.cb.onCentreMove(c.id, p.lng, p.lat, this); });
          mk._sub = sub;
          this.centreMarkers.set(c.id, mk);
        } else mk.setLngLat([c.lon, c.lat]);
        mk._sub.textContent = c.devices ? c.devices.toLocaleString() : '';
      }
    }
    setDepot(d) {
      if (!this.depotMarker) {
        const el = document.createElement('div'); el.className = 'mk-depot'; el.title = 'Van depot — drag to move';
        el.appendChild(document.createElement('i'));
        this.depotMarker = new maplibregl.Marker({ element: el, draggable: true }).setLngLat([d.lon, d.lat]).addTo(this.map);
        this.depotMarker.on('dragend', () => { const p = this.depotMarker.getLngLat(); this.cb.onDepotMove(p.lng, p.lat, this); });
      } else this.depotMarker.setLngLat([d.lon, d.lat]);
    }

    // Live GPS positions from the driver app
    setGpsVans(list) {
      for (const v of list) {
        let mk = this.gpsMarkers.get(v.van);
        if (!mk) {
          const el = document.createElement('div'); el.className = 'mk-gps';
          const s = document.createElement('span'); s.textContent = 'GPS V' + v.van; el.appendChild(s);
          mk = new maplibregl.Marker({ element: el }).setLngLat([v.lon, v.lat]).addTo(this.map);
          this.gpsMarkers.set(v.van, mk);
        }
        mk.setLngLat([v.lon, v.lat]);
        mk.getElement().classList.toggle('stale', Date.now() / 1000 - v.updated_at > 120);
      }
    }

    clearGps() { this.gpsMarkers.forEach(m => m.remove()); this.gpsMarkers.clear(); }

    update(engine, pulses, simMin) {
      if (!this.map.getSource('routes')) return;
      // day/night shade from simulated local time
      const h = (simMin % 1440) / 60;
      const night = h < 5 || h >= 20.5 ? 0.42 : h < 7 ? 0.42 * (7 - h) / 2 : h >= 18.5 ? 0.42 * (h - 18.5) / 2 : 0;
      if (Math.abs(night - (this._night || 0)) > 0.01) { this._night = night; this.map.setPaintProperty('night', 'fill-opacity', night); }

      const tripsKey = engine.trips.map(t => t.van.id + ':' + t.t0).join('|');
      if (tripsKey !== this.tripsKey) {
        this.tripsKey = tripsKey;
        this.map.getSource('routes').setData({ type: 'FeatureCollection', features: engine.trips.map(t => ({
          type: 'Feature', geometry: { type: 'LineString', coordinates: t.path }, properties: { van: t.van.id } })) });
      }
      this.map.getSource('drops').setData({ type: 'FeatureCollection', features: engine.dropPositions().map(p => ({
        type: 'Feature', geometry: { type: 'Point', coordinates: [p.lon, p.lat] }, properties: {} })) });
      this.map.getSource('pulses').setData({ type: 'FeatureCollection', features: pulses.map(p => ({
        type: 'Feature', geometry: { type: 'Point', coordinates: [p.lon, p.lat] }, properties: { age: p.age, color: p.color } })) });

      const vans = engine.vanPositions();
      const mapBearing = this.map.getBearing();
      for (const v of vans) {
        let mk = this.vanMarkers.get(v.id);
        if (!mk) {
          const el = document.createElement('div'); el.className = 'mk-van';
          const body = document.createElement('div'); body.className = 'truck'; body.innerHTML = TRUCK_SVG.replace(/COLOR/g, C.door);
          const lab = document.createElement('span'); lab.textContent = 'V' + v.id;
          el.append(body, lab);
          mk = new maplibregl.Marker({ element: el }).setLngLat([v.lon, v.lat]).addTo(this.map);
          mk._body = body;
          this.vanMarkers.set(v.id, mk);
        }
        mk.setLngLat([v.lon, v.lat]);
        mk._body.style.transform = `rotate(${(v.bearing || 0) - mapBearing}deg)`;
        mk.getElement().classList.toggle('collecting', v.state === 'collecting');
        mk.getElement().title = v.stops ? `Van ${v.id}: ${v.stopsDone}/${v.stops} pickups` : `Van ${v.id}: at depot`;
      }
      for (const [id, mk] of this.vanMarkers) if (!vans.find(v => v.id === id)) { mk.remove(); this.vanMarkers.delete(id); }
      // trails follow the actual route geometry (last 75 simulated minutes)
      this.map.getSource('trails').setData({ type: 'FeatureCollection', features: engine.vanTrails(75).map(t => ({
        type: 'Feature', geometry: { type: 'LineString', coordinates: t.coords }, properties: { van: t.id } })) });
    }

    popup(lon, lat, node) {
      if (this.pop) this.pop.remove();
      this.pop = new maplibregl.Popup({ maxWidth: '320px', className: 'twin-pop' }).setLngLat([lon, lat]).setDOMContent(node).addTo(this.map);
    }
    destroy() { this.map.remove(); }
  }
  root.View2D = View2D;
})(window);
