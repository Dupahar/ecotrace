/* EcoTrace Live Twin — 3D view (CesiumJS). With a Cesium ion token: world terrain, OSM 3D buildings, satellite imagery. */
(function (root) {
  'use strict';
  const C = root.TWIN_COLORS;

  class View3D {
    constructor(container, settings, cb) {
      this.cb = cb; this.kind = '3d';
      const Cesium = root.Cesium;
      this.Cesium = Cesium;
      const ion = root.TwinServices.has(settings.CESIUM_ION_TOKEN);
      Cesium.Ion.defaultAccessToken = ion ? settings.CESIUM_ION_TOKEN.trim() : '';
      this.hasIon = ion;
      const mapbox = root.TwinServices.has(settings.MAPBOX_TOKEN);
      let baseLayer, name;
      if (ion) {
        baseLayer = Cesium.ImageryLayer.fromWorldImagery({});
        name = 'Cesium ion: world imagery + world terrain + OSM 3D buildings';
      } else if (mapbox) {
        baseLayer = new Cesium.ImageryLayer(new Cesium.UrlTemplateImageryProvider({
          url: `https://api.mapbox.com/styles/v1/mapbox/dark-v11/tiles/256/{z}/{x}/{y}?access_token=${encodeURIComponent(settings.MAPBOX_TOKEN.trim())}`,
          maximumLevel: 19, credit: new Cesium.Credit('© Mapbox © OpenStreetMap contributors') }));
        name = 'Mapbox dark raster (add a Cesium ion token for terrain + 3D buildings)';
      } else {
        // No-key fallback: OpenStreetMap standard tiles, darkened. Light use only (OSMF tile usage policy).
        baseLayer = new Cesium.ImageryLayer(new Cesium.OpenStreetMapImageryProvider({ url: 'https://tile.openstreetmap.org/' }),
          { brightness: 0.35, saturation: 0.15, contrast: 1.2 });
        name = 'OpenStreetMap (darkened; add a Cesium ion token for terrain + 3D buildings)';
      }
      const opts = { baseLayer, baseLayerPicker: false, geocoder: false, homeButton: false, sceneModePicker: false,
        navigationHelpButton: false, animation: false, timeline: false, fullscreenButton: false, infoBox: false,
        selectionIndicator: false, shouldAnimate: false };
      if (ion) opts.terrain = Cesium.Terrain.fromWorldTerrain();
      this.viewer = new Cesium.Viewer(container, opts);
      this.basemapName = name;
      const v = this.viewer;
      v.scene.globe.enableLighting = true;
      v.scene.globe.depthTestAgainstTerrain = false;
      v.scene.fog.enabled = true;
      if (ion) Cesium.createOsmBuildingsAsync().then(t => { this.buildings = t; v.scene.primitives.add(t); }).catch(e => console.warn('OSM buildings unavailable', e));

      this.points = v.scene.primitives.add(new Cesium.PointPrimitiveCollection());
      this.dropPts = v.scene.primitives.add(new Cesium.PointPrimitiveCollection());
      this.colors = {};
      // In 3D the ground is lighter than the 2D basemap, so undecided households get a lighter fill (filled dot, never a ring).
      for (const [k, hex] of Object.entries({ door: C.door, drop: C.drop, pending: C.pending, idle: '#a8a8a8', none: '#6b6b6b', unmet: C.unmet })) {
        this.colors[k] = Cesium.Color.fromCssColorString(hex);
      }
      this.centreEnts = new Map(); this.vanEnts = new Map(); this.routeEnts = []; this.realEnts = new Map(); this.gpsEnts = new Map();
      this.ready = Promise.resolve();
      // epoch for sun lighting: 1 Dec 2026 00:00 IST (UTC+05:30) = 30 Nov 2026 18:30 UTC
      this.epoch = Cesium.JulianDate.fromIso8601('2026-11-30T18:30:00Z');

      const handler = new Cesium.ScreenSpaceEventHandler(v.scene.canvas);
      handler.setInputAction(click => {
        const ray = v.camera.getPickRay(click.position);
        const cart = ray && v.scene.globe.pick(ray, v.scene);
        if (cart && this.cb.onMapClick) {
          const c = Cesium.Cartographic.fromCartesian(cart);
          if (this.cb.onMapClick(Cesium.Math.toDegrees(c.longitude), Cesium.Math.toDegrees(c.latitude))) return;
        }
        const picked = v.scene.pick(click.position);
        if (picked && picked.primitive && picked.primitive._hhId != null) {
          const h = picked.primitive;
          this.cb.onHousehold(h._hhId, { lng: h._lon, lat: h._lat });
        }
      }, Cesium.ScreenSpaceEventType.LEFT_CLICK);
      this.handler = handler;
    }

    colorFor(state) {
      const c = this.colors;
      return state === 'collected-door' ? c.door : state === 'collected-drop' ? c.drop
        : (state === 'queued' || state === 'assigned' || state === 'travelling') ? c.pending
        : state === 'idle' ? c.idle : (state === 'blocked' || state === 'cancelled') ? c.unmet : c.none;
    }

    fit(anchors) {
      if (!anchors.length) return;
      const Cesium = this.Cesium;
      const lon = anchors.reduce((a, x) => a + x.lon, 0) / anchors.length, lat = anchors.reduce((a, x) => a + x.lat, 0) / anchors.length;
      this.viewer.camera.flyTo({ destination: Cesium.Cartesian3.fromDegrees(lon, lat - 0.11, 9500),
        orientation: { heading: 0, pitch: Cesium.Math.toRadians(-38), roll: 0 }, duration: 2 });
    }
    flyTo(lon, lat) {
      const Cesium = this.Cesium;
      this.viewer.camera.flyTo({ destination: Cesium.Cartesian3.fromDegrees(lon, lat - 0.006, 650),
        orientation: { heading: 0, pitch: Cesium.Math.toRadians(-40), roll: 0 }, duration: 1.5 });
    }
    setHeatmap() { /* 2D only */ }
    syncCamera() { /* compare mode is 2D only */ }

    // Microsoft building footprints as boxes of equal area (heights illustrative), within 6 km of the area centre (max 60k).
    setBuildings(B, households, anchors) {
      if (!B || !anchors || !anchors.length) return;
      const Cesium = this.Cesium;
      const lon0 = anchors.reduce((a, x) => a + x.lon, 0) / anchors.length, lat0 = anchors.reduce((a, x) => a + x.lat, 0) / anchors.length;
      const kx = 111.32 * Math.cos(lat0 * Math.PI / 180);
      const order = Array.from({ length: B.lon.length }, (_, i) => i)
        .map(i => [i, ((B.lon[i] - lon0) * kx) ** 2 + ((B.lat[i] - lat0) * 110.574) ** 2]).filter(x => x[1] <= 36).sort((a, b) => a[1] - b[1]).slice(0, 60000);
      const used = new Set((households || []).map(h => h.buildingIdx).filter(i => i >= 0));
      const place = base => {
        const inst = order.map(([i]) => {
          const side = Math.sqrt(Math.max(B.area[i], 20));
          const floors = 1 + ((i * 2654435761) >>> 0) % (B.area[i] > 1200 ? 4 : 3), hgt = floors * 3.2;
          const centre = Cesium.Cartesian3.fromDegrees(B.lon[i], B.lat[i], base + hgt / 2);
          return new Cesium.GeometryInstance({
            geometry: Cesium.BoxGeometry.fromDimensions({ dimensions: new Cesium.Cartesian3(side, side, hgt), vertexFormat: Cesium.PerInstanceColorAppearance.VERTEX_FORMAT }),
            modelMatrix: Cesium.Transforms.eastNorthUpToFixedFrame(centre),
            attributes: { color: Cesium.ColorGeometryInstanceAttribute.fromColor(Cesium.Color.fromCssColorString(used.has(i) ? '#5a6576' : '#3a414c').withAlpha(0.92)) },
          });
        });
        if (this.bldPrim) this.viewer.scene.primitives.remove(this.bldPrim);
        this.bldPrim = this.viewer.scene.primitives.add(new Cesium.Primitive({ geometryInstances: inst, appearance: new Cesium.PerInstanceColorAppearance({ translucent: false }), asynchronous: true }));
      };
      if (this.hasIon) {   // one terrain sample at the centre as base elevation (area is fairly flat; approximation)
        Cesium.sampleTerrainMostDetailed(this.viewer.terrainProvider, [Cesium.Cartographic.fromDegrees(lon0, lat0)])
          .then(r => place(r[0].height || 0)).catch(() => place(0));
      } else place(0);
    }
    clearGps() { this.gpsEnts.forEach(e => this.viewer.entities.remove(e)); this.gpsEnts.clear(); }
    setGpsVans(list) {
      const Cesium = this.Cesium;
      for (const v of list) {
        let e = this.gpsEnts.get(v.van);
        if (!e) {
          e = this.viewer.entities.add({ point: { pixelSize: 16, color: Cesium.Color.fromCssColorString(C.drop), outlineColor: Cesium.Color.WHITE, outlineWidth: 3,
              heightReference: Cesium.HeightReference.CLAMP_TO_GROUND, disableDepthTestDistance: Number.POSITIVE_INFINITY },
            label: { text: 'GPS V' + v.van, font: '700 12px system-ui, sans-serif', pixelOffset: new Cesium.Cartesian2(0, -22),
              heightReference: Cesium.HeightReference.CLAMP_TO_GROUND, disableDepthTestDistance: Number.POSITIVE_INFINITY } });
          this.gpsEnts.set(v.van, e);
        }
        e.position = Cesium.Cartesian3.fromDegrees(v.lon, v.lat);
      }
    }

    setHouseholds(hh) {
      const Cesium = this.Cesium;
      this.hhRef = hh; this.points.removeAll(); this.pointById = [];
      for (const h of hh.filter(x => !x.real)) {
        const p = this.points.add({ position: Cesium.Cartesian3.fromDegrees(h.lon, h.lat, 4), pixelSize: h.state === 'none' ? 2 : 5,
          color: this.colorFor(h.state), disableDepthTestDistance: Number.POSITIVE_INFINITY });
        p.outlineColor = Cesium.Color.BLACK; p.outlineWidth = 1;
        p._hhId = h.id; p._lon = h.lon; p._lat = h.lat;
        this.pointById[h.id] = p;
      }
      if (this.hasIon) {   // lift households onto terrain
        const carto = hh.map(h => Cesium.Cartographic.fromDegrees(h.lon, h.lat));
        Cesium.sampleTerrainMostDetailed(this.viewer.terrainProvider, carto).then(res => {
          res.forEach((c, i) => { const p = this.pointById[hh[i].id]; if (p) p.position = Cesium.Cartesian3.fromRadians(c.longitude, c.latitude, (c.height || 0) + 4); });
        }).catch(e => console.warn('terrain sampling failed', e));
      }
    }
    refreshStates() {
      if (!this.hhRef) return;
      const Cesium = this.Cesium;
      for (const h of this.hhRef) {
        if (h.real) {   // real bookings: star label, coloured by status
          let e = this.realEnts.get(h.id);
          if (!e) {
            e = this.viewer.entities.add({ position: Cesium.Cartesian3.fromDegrees(h.lon, h.lat),
              label: { text: '★', font: '700 26px system-ui, sans-serif', outlineWidth: 3, style: Cesium.LabelStyle.FILL_AND_OUTLINE,
                outlineColor: Cesium.Color.BLACK, heightReference: Cesium.HeightReference.CLAMP_TO_GROUND, disableDepthTestDistance: Number.POSITIVE_INFINITY } });
            this.realEnts.set(h.id, e);
          }
          e.label.fillColor = h.state === 'collected-door' ? Cesium.Color.fromCssColorString(C.door) : h.state === 'cancelled' ? Cesium.Color.GRAY : Cesium.Color.fromCssColorString(C.pending);
          continue;
        }
        const p = this.pointById[h.id];
        if (!p) continue;
        p.color = this.colorFor(h.state);
        const pending = h.state === 'queued' || h.state === 'assigned' || h.state === 'travelling';
        p.pixelSize = h.state === 'none' ? 2 : pending ? 8 : 5;
        const unmet = h.state === 'blocked' || h.state === 'cancelled';
        p.outlineColor = unmet ? this.colors.unmet : this.Cesium.Color.BLACK;   // only unmet demand reads as a hollow ring
        p.outlineWidth = unmet ? 1.5 : 1;
        if (unmet) p.color = this.Cesium.Color.TRANSPARENT;
      }
    }

    setCentres(centres) {
      const Cesium = this.Cesium, v = this.viewer;
      for (const [id, e] of this.centreEnts) if (!centres.find(c => c.id === id)) { v.entities.remove(e); this.centreEnts.delete(id); }
      for (const c of centres) {
        let e = this.centreEnts.get(c.id);
        const pos = Cesium.Cartesian3.fromDegrees(c.lon, c.lat);
        const height = 80 + Math.min(600, c.devices * 0.6); // tower height grows with devices collected
        if (!e) {
          e = v.entities.add({ position: pos,
            cylinder: { length: height, topRadius: 70, bottomRadius: 70, material: Cesium.Color.fromCssColorString(C.drop).withAlpha(0.75),
              heightReference: Cesium.HeightReference.RELATIVE_TO_GROUND },
            label: { text: '', font: '600 13px system-ui, sans-serif', fillColor: Cesium.Color.WHITE, showBackground: true,
              backgroundColor: Cesium.Color.fromCssColorString('#191919').withAlpha(0.8), pixelOffset: new Cesium.Cartesian2(0, -24),
              heightReference: Cesium.HeightReference.CLAMP_TO_GROUND, disableDepthTestDistance: Number.POSITIVE_INFINITY } });
          this.centreEnts.set(c.id, e);
        }
        e.position = pos;
        e.cylinder.length = height;
        e.label.text = `C${c.id} · ${c.devices.toLocaleString()} devices`;
      }
    }
    setDepot(d) {
      const Cesium = this.Cesium;
      if (!this.depotEnt) {
        this.depotEnt = this.viewer.entities.add({
          box: { dimensions: new Cesium.Cartesian3(120, 120, 60), material: Cesium.Color.fromCssColorString('#efefef').withAlpha(0.85),
            heightReference: Cesium.HeightReference.RELATIVE_TO_GROUND },
          label: { text: 'Depot', font: '600 12px system-ui, sans-serif', pixelOffset: new Cesium.Cartesian2(0, -22),
            heightReference: Cesium.HeightReference.CLAMP_TO_GROUND, disableDepthTestDistance: Number.POSITIVE_INFINITY } });
      }
      this.depotEnt.position = Cesium.Cartesian3.fromDegrees(d.lon, d.lat);
    }

    update(engine) {
      const Cesium = this.Cesium, v = this.viewer;
      v.clock.currentTime = Cesium.JulianDate.addMinutes(this.epoch, engine.now, new Cesium.JulianDate());
      // routes
      const key = engine.trips.map(t => t.van.id + ':' + t.t0).join('|');
      if (key !== this.tripsKey) {
        this.tripsKey = key;
        this.routeEnts.forEach(e => v.entities.remove(e));
        this.routeEnts = engine.trips.map(t => v.entities.add({ polyline: {
          positions: Cesium.Cartesian3.fromDegreesArray(t.path.flat()), width: 4, clampToGround: true,
          material: new Cesium.PolylineGlowMaterialProperty({ glowPower: 0.25, color: Cesium.Color.fromCssColorString(C.door) }) } }));
      }
      // vans
      const vans = engine.vanPositions();
      for (const p of vans) {
        let e = this.vanEnts.get(p.id);
        if (!e) {
          e = v.entities.add({
            box: { dimensions: new Cesium.Cartesian3(30, 13, 14), material: Cesium.Color.WHITE, outline: true, outlineColor: Cesium.Color.fromCssColorString(C.door),
              heightReference: Cesium.HeightReference.RELATIVE_TO_GROUND },
            point: { pixelSize: 9, color: Cesium.Color.fromCssColorString(C.door), heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
              disableDepthTestDistance: Number.POSITIVE_INFINITY },
            label: { text: 'V' + p.id, font: '700 12px system-ui, sans-serif', pixelOffset: new Cesium.Cartesian2(0, -22),
              heightReference: Cesium.HeightReference.CLAMP_TO_GROUND, disableDepthTestDistance: Number.POSITIVE_INFINITY } });
          this.vanEnts.set(p.id, e);
        }
        const pos = Cesium.Cartesian3.fromDegrees(p.lon, p.lat, 7);
        e.position = pos;
        e.orientation = Cesium.Transforms.headingPitchRollQuaternion(pos, new Cesium.HeadingPitchRoll(Cesium.Math.toRadians((p.bearing || 0) - 90), 0, 0));
      }
      for (const [id, e] of this.vanEnts) if (!vans.find(x => x.id === id)) { v.entities.remove(e); this.vanEnts.delete(id); }
      // drop-off trips
      this.dropPts.removeAll();
      for (const p of engine.dropPositions()) {
        this.dropPts.add({ position: Cesium.Cartesian3.fromDegrees(p.lon, p.lat, 6), pixelSize: 6, color: this.colors.drop,
          outlineColor: Cesium.Color.BLACK, outlineWidth: 1, disableDepthTestDistance: Number.POSITIVE_INFINITY });
      }
    }

    popup(lon, lat, node) { this.cb.showFloatingPopup(node); }
    destroy() { this.handler.destroy(); this.viewer.destroy(); }
  }
  root.View3D = View3D;
})(window);
