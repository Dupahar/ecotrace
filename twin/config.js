/*
 * EcoTrace Live Twin — configuration.
 *
 * API keys: paste them here OR in the in-app Settings panel (stored in this browser's localStorage only).
 *   MAPBOX_TOKEN      public token (starts with "pk."). Enables Mapbox basemap, geocoding and road routing.
 *                     Create at https://account.mapbox.com/access-tokens/ and restrict it to your URL.
 *   CESIUM_ION_TOKEN  enables Cesium World Terrain + Cesium OSM Buildings in the 3D view.
 *                     Create at https://ion.cesium.com/tokens
 *
 * These are browser-side tokens: anyone who opens the app can read them. Use URL-restricted public tokens,
 * never secret tokens, and do not publish this file with real tokens in it.
 *
 * Without keys the twin still runs, using free no-key services:
 *   basemap  CARTO dark-matter (vector, via MapLibre)         — https://carto.com/basemaps
 *   geocoder OpenStreetMap Nominatim (max 1 request / second)  — https://operations.osmfoundation.org/policies/nominatim/
 *   routing  OSRM public demo server (light use only)          — https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server
 */
window.ECOTRACE_CONFIG = {
  MAPBOX_TOKEN: '',
  CESIUM_ION_TOKEN: '',

  geocoder: 'auto',      // 'auto' (Mapbox if token, else Nominatim) | 'mapbox' | 'nominatim' | 'off'
  routing: 'auto',       // 'auto' (Mapbox if token, else OSRM demo) | 'mapbox' | 'osrm' | 'straight'
  basemap: 'auto',       // 'auto' (Mapbox dark if token, else CARTO dark) | 'mapbox' | 'carto'

  country: 'in',         // country filter for PIN-code geocoding
  clusterRadiusKm: 40,   // PIN codes farther than this from the main cluster are excluded from the map area

  // Manual fallback if geocoding is off or fails: [{pin, lon, lat}]. Leave empty to pick on the map.
  manualAnchors: [],
};
