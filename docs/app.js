/* Arabia 3D — MapLibre viewer. No basemap: background colour + own layers only. */

const TERRAIN_TILES = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png';
const TERRAIN_ATTR =
  'Terrain: <a href="https://registry.opendata.aws/terrain-tiles/">Mapzen Terrain Tiles (AWS Open Data)</a>; ' +
  'SRTM and GMTED2010 courtesy of the U.S. Geological Survey, ETOPO1 by NOAA ' +
  '(<a href="https://github.com/tilezen/joerd/blob/master/docs/attribution.md">full credits</a>)';
const GEO_ATTR = '<a href="https://doi.org/10.3133/ofr97470B">USGS OFR 97-470B (geo2bg)</a>';
const NE_ATTR = '<a href="https://www.naturalearthdata.com/">Natural Earth</a>';
const OSM_ATTR = '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> (ODbL)';
const GVP_ATTR = 'Volcanoes: <a href="https://volcano.si.edu/">Smithsonian Global Volcanism Program</a>';
const PB_ATTR = 'Plate boundaries: <a href="https://doi.org/10.1029/2001GC000252">Bird (2003)</a>, ' +
  '<a href="https://github.com/fraxen/tectonicplates">Ahlenius/Nordpil</a> (ODC-BY)';

translatePage();   // index.html in the language of the page (i18n.js, ar.js)
// Arabic: the page is mirrored (panel and cards on the right), so the map buttons go to the left. The map is not.
const END = AR ? 'left' : 'right';
const mirrored = (p) => (AR ? { ...p, left: p.right, right: p.left } : p);   // camera padding
// Arabic letters are joined, and written from right to left, by this MapLibre plugin.
if (AR) maplibregl.setRTLTextPlugin('https://unpkg.com/@mapbox/mapbox-gl-rtl-text@0.3.0/dist/mapbox-gl-rtl-text.js', false);
// Name of a map feature. Cities carry their Arabic name (scripts/cities.csv); the other names are in ar.js.
const NAME = AR ? ['coalesce', ['get', 'name_ar'], ['match', ['get', 'name'], ...Object.entries(AR_TERMS).flat(), ['get', 'name']]] : ['get', 'name'];

const DEFAULT_EXAG = 1.5;
const DEFAULT_OPACITY = 0.75;

// ---- 3D view settings ----
// Scale-aware vertical exaggeration. Relief is tiny next to regional distances (with the whole peninsula on
// screen, 3,000 m is about one pixel), so in Auto mode the factor grows as the map zooms out, as on a
// raised-relief map: 1.5x from zoom 9.9 inwards, x1.67 per zoom level outwards, capped at 16x (zoom <= 5.3).
// Until v1.1.0 it fell more slowly (1.5x only from zoom 11.5), which made close-up ranges such as the Hajar spiky.
const EXAG_FAR = 16, EXAG_Z0 = 9.9, EXAG_RATE = 0.74;
const autoExag = (z) => Math.min(EXAG_FAR, Math.max(DEFAULT_EXAG, DEFAULT_EXAG * 2 ** (EXAG_RATE * (EXAG_Z0 - z))));
// Relief shading: four lights fanned over 135 degrees (multidirectional hillshade), so a scarp is shaded
// whichever way it faces. The angle is the azimuth of the main light, clockwise from north (315 = north-west).
// The light is fixed to the map, not to the screen: under 3D terrain MapLibre caches the shaded tiles, so a
// screen-anchored light does not follow a rotation and tiles drawn at different bearings end up lit differently.
const DEFAULT_LIGHT = 315;
const lightFan = (d) => [-90, -45, 0, 45].map((o) => (((d + o) % 360) + 360) % 360);
// Shading strength by zoom, times the Display slider (k, 1 = default): full strength in regional views; lighter
// close in, where the 3D surface itself carries the relief and DEM noise would show.
const SHADE_STOPS = [[5, 0.7], [8, 0.7], [10, 0.52], [12, 0.38]];
const shadeExpr = (k) => ['interpolate', ['linear'], ['zoom'], ...SHADE_STOPS.flatMap(([z, v]) => [z, Math.min(1, v * k)])];
const PENINSULA = [[34.4, 12.4], [60.0, 32.2]];

const FONT = ['Noto Sans Regular'];
const FONT_BOLD = ['Noto Sans Bold'];

const demSource = () => ({
  type: 'raster-dem',
  tiles: [TERRAIN_TILES],
  encoding: 'terrarium',
  tileSize: 256,
  maxzoom: 15,
  attribution: TERRAIN_ATTR,
});

// Phone layout: narrow screens, and low ones (a phone held sideways). Same query as in style.css.
const PHONE = window.matchMedia('(max-width: 700px), (max-height: 500px)');
const isPhone = () => PHONE.matches;
const isSideways = () => isPhone() && window.innerWidth > 700;
const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
// Home view: whole peninsula. Phones get a flatter camera and room below for the intro card.
const HOME_PITCH = () => (isPhone() ? 20 : 45);
const HOME_PADDING = () => (isSideways() ? mirrored({ top: 15, bottom: 45, left: 20, right: 60 }) : isPhone() ? { top: 60, bottom: 170, left: 10, right: 10 } : 30);

const style = {
  version: 8,
  glyphs: 'https://demotiles.maplibre.org/font/{fontstack}/{range}.pbf',
  // Sky above the horizon and haze over distant terrain (MapLibre draws the haze from 60 degrees of pitch):
  // depth cues for oblique views. Neutral colours, so the geology colours stay true.
  sky: {
    'sky-color': '#a9cbe8', 'horizon-color': '#f2f5f7', 'fog-color': '#e6ebef',
    'sky-horizon-blend': 0.6, 'horizon-fog-blend': 0.6, 'fog-ground-blend': 0.55, 'atmosphere-blend': 0,
  },
  sources: {
    // Two sources on the same tiles: MapLibre recommends separate sources for terrain and hillshade.
    'dem-terrain': demSource(),
    'dem-hillshade': demSource(),
    'dem-relief': demSource(),
    geology: { type: 'geojson', data: 'data/geology.geojson', attribution: GEO_ATTR },
    // Contacts between different units (no lines inside a unit). Drawn from zoom 8, so loaded only when needed.
    contacts: { type: 'geojson', data: { type: 'FeatureCollection', features: [] } },
    roads: { type: 'geojson', data: 'data/roads.geojson', attribution: OSM_ATTR },
    cities: { type: 'geojson', data: 'data/cities.geojson', attribution: NE_ATTR },
    tour: { type: 'geojson', data: { type: 'FeatureCollection', features: [] } },
    plates: { type: 'geojson', data: 'data/plates.geojson', attribution: PB_ATTR },
    volcanoes: { type: 'geojson', data: 'data/volcanoes.geojson', attribution: GVP_ATTR },
    sites: { type: 'geojson', data: 'data/geoheritage.geojson' },
    profile: { type: 'geojson', data: { type: 'FeatureCollection', features: [] } },
  },
  layers: [
    { id: 'background', type: 'background', paint: { 'background-color': '#d7dde2' } },
    // Sea floor coloured by depth from the same Terrarium tiles (bathymetry: ETOPO1/GEBCO); land stays transparent.
    {
      id: 'sea-depth', type: 'color-relief', source: 'dem-relief',
      paint: {
        'color-relief-color': ['interpolate', ['linear'], ['elevation'],
          -6000, '#12355b', -4500, '#1a4a7a', -3000, '#25629a', -2000, '#3779b3', -1200, '#5293c7',
          -600, '#73acd8', -200, '#98c5e5', -60, '#b9d8ee', -10, '#d2e6f3', -0.5, '#dcebf4', 0, 'rgba(220,235,244,0)'],
      },
    },
    {
      id: 'geology-fill', type: 'fill', source: 'geology',
      paint: { 'fill-color': ['get', 'level1_colour'], 'fill-opacity': DEFAULT_OPACITY },
    },
    {
      id: 'hillshade', type: 'hillshade', source: 'dem-hillshade',
      paint: {
        'hillshade-method': 'multidirectional',
        'hillshade-illumination-anchor': 'map',
        'hillshade-illumination-direction': lightFan(DEFAULT_LIGHT),
        'hillshade-illumination-altitude': 30,   // sin 30 = 0.5: flat ground stays unshaded
        'hillshade-exaggeration': shadeExpr(1),
        'hillshade-shadow-color': 'rgba(18, 18, 40, 0.65)',
        'hillshade-highlight-color': 'rgba(255, 255, 255, 0.3)',
      },
    },
    {
      id: 'geology-line', type: 'line', source: 'contacts', minzoom: 8,
      paint: {
        'line-color': 'rgba(40, 40, 40, 0.55)',
        'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.3, 12, 1],
      },
    },
    // Plate boundaries (Bird 2003): drawn over the sea shading, under roads and labels.
    {
      id: 'plates-casing', type: 'line', source: 'plates',
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': 'rgba(255,255,255,0.75)', 'line-width': ['interpolate', ['linear'], ['zoom'], 3, 3, 8, 6] },
    },
    {
      id: 'plates', type: 'line', source: 'plates', filter: ['!=', ['get', 'cls'], 'convergent'],
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: {
        'line-color': ['match', ['get', 'cls'], 'spreading', '#c0262d', '#1d232a'],
        'line-width': ['interpolate', ['linear'], ['zoom'], 3, 1.6, 8, 3.2],
      },
    },
    {
      id: 'plates-conv', type: 'line', source: 'plates', filter: ['==', ['get', 'cls'], 'convergent'],
      layout: { 'line-join': 'round' },
      paint: {
        'line-color': '#6b2d8c',
        'line-width': ['interpolate', ['linear'], ['zoom'], 3, 1.6, 8, 3.2],
        'line-dasharray': [3, 1.5],
      },
    },
    // Tour: outline of the polygons a stop is about (filter set per stop).
    {
      id: 'focus-glow', type: 'line', source: 'geology', layout: { visibility: 'none' },
      paint: { 'line-color': '#ffffff', 'line-width': 6, 'line-blur': 1.5, 'line-opacity': 0.95 },
    },
    {
      id: 'focus-line', type: 'line', source: 'geology', layout: { visibility: 'none' },
      paint: { 'line-color': '#b3122e', 'line-width': 2.4 },
    },
    {
      id: 'roads-primary', type: 'line', source: 'roads', minzoom: 6,
      filter: ['==', ['get', 'class'], 'primary'],
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: {
        'line-color': '#555555',
        'line-opacity': 0.85,
        'line-width': ['interpolate', ['linear'], ['zoom'], 6, 0.6, 10, 1.6, 14, 3],
      },
    },
    {
      id: 'roads-trunk', type: 'line', source: 'roads',
      filter: ['==', ['get', 'class'], 'trunk'],
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: {
        'line-color': '#3d2b2b',
        'line-opacity': 0.85,
        'line-width': ['interpolate', ['linear'], ['zoom'], 4, 0.6, 8, 1.6, 14, 4],
      },
    },
    {
      id: 'roads-motorway', type: 'line', source: 'roads',
      filter: ['==', ['get', 'class'], 'motorway'],
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: {
        'line-color': '#5a1e1e',
        'line-opacity': 0.9,
        'line-width': ['interpolate', ['linear'], ['zoom'], 4, 1, 8, 2.4, 14, 6],
      },
    },
    // City dots. Visibility by scalerank tier; capitals drawn as squares (larger, inverted).
    ...cityLayers(),
    // Elevation profile line.
    {
      id: 'profile-casing', type: 'line', source: 'profile',
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': '#ffffff', 'line-width': 6 },
    },
    {
      id: 'profile-line', type: 'line', source: 'profile',
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': '#0b5cad', 'line-width': 3 },
    },
    // Explore points: volcanoes (triangle-like dark-orange dots) and geoheritage sites (teal).
    {
      id: 'volcs', type: 'circle', source: 'volcanoes',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 4, 4.5, 9, 7],
        'circle-color': '#c2410c', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 1.8,
        'circle-pitch-alignment': 'viewport',
      },
    },
    {
      id: 'sites', type: 'circle', source: 'sites',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 4, 4.5, 9, 7],
        'circle-color': ['case', ['==', ['get', 'kind'], 'Geopark'], '#0e7490', '#0f766e'],
        'circle-stroke-color': '#ffffff', 'circle-stroke-width': 1.8,
        'circle-pitch-alignment': 'viewport',
      },
    },
    {
      id: 'volcs-label', type: 'symbol', source: 'volcanoes', minzoom: 5.5,
      layout: {
        'text-field': NAME, 'text-font': FONT_BOLD, 'text-size': 11.5,
        'text-variable-anchor': ['top', 'bottom', 'right', 'left'], 'text-radial-offset': 0.9, 'text-padding': 2,
      },
      paint: { 'text-color': '#9a3412', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 },
    },
    {
      id: 'sites-label', type: 'symbol', source: 'sites', minzoom: 6,
      layout: {
        'text-field': NAME, 'text-font': FONT_BOLD, 'text-size': 11.5,
        'text-variable-anchor': ['top', 'bottom', 'right', 'left'], 'text-radial-offset': 0.9, 'text-padding': 2,
        'text-max-width': 12,
      },
      paint: { 'text-color': '#115e59', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 },
    },
    // Tour annotations: escarpment lines for the active stop (flags and area labels are DOM markers).
    {
      id: 'tour-line-casing', type: 'line', source: 'tour', filter: ['==', ['geometry-type'], 'LineString'],
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': '#ffffff', 'line-width': 6, 'line-opacity': 0.85 },
    },
    {
      id: 'tour-line', type: 'line', source: 'tour', filter: ['==', ['geometry-type'], 'LineString'],
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': '#b3122e', 'line-width': 3, 'line-dasharray': [2, 1.2] },
    },
    {
      id: 'tour-line-label', type: 'symbol', source: 'tour', filter: ['==', ['geometry-type'], 'LineString'],
      layout: {
        'symbol-placement': 'line', 'text-field': NAME, 'text-font': FONT_BOLD,
        'text-size': 13, 'text-offset': [0, -1.1], 'text-letter-spacing': AR ? 0 : 0.05, 'symbol-spacing': 320,
      },
      paint: { 'text-color': '#b3122e', 'text-halo-color': '#ffffff', 'text-halo-width': 2 },
    },
  ],
};

// Scalerank tiers -> minimum zoom at which a city appears.
function cityLayers() {
  const tiers = [
    { id: 'a', filter: ['<=', ['get', 'scalerank'], 4], minzoom: 0 },
    { id: 'b', filter: ['all', ['>', ['get', 'scalerank'], 4], ['<=', ['get', 'scalerank'], 7]], minzoom: 5.3 },
    { id: 'c', filter: ['>', ['get', 'scalerank'], 7], minzoom: 6.3 },
  ];
  const capital = ['==', ['get', 'capital'], 1];
  const layers = [];
  for (const t of tiers) {
    layers.push({
      id: `city-dot-${t.id}`, type: 'circle', source: 'cities', minzoom: t.minzoom, filter: t.filter,
      paint: {
        'circle-radius': ['case', capital, 4.5, 3],
        'circle-color': ['case', capital, '#1d1d1d', '#ffffff'],
        'circle-stroke-color': ['case', capital, '#ffffff', '#1d1d1d'],
        'circle-stroke-width': ['case', capital, 1.5, 1.4],
        'circle-pitch-alignment': 'viewport',
      },
    });
  }
  // Labels after all dots so they draw on top; higher tiers placed first.
  for (const t of tiers) {
    layers.push({
      id: `city-label-${t.id}`, type: 'symbol', source: 'cities', minzoom: t.minzoom, filter: t.filter,
      layout: {
        'text-field': NAME,
        'text-font': ['case', capital, ['literal', FONT_BOLD], ['literal', FONT]],
        'text-size': ['case', capital, 14, ['<=', ['get', 'scalerank'], 4], 13, 12],
        'text-variable-anchor': ['left', 'right', 'top', 'bottom'],
        'text-radial-offset': 0.6,
        'text-justify': 'auto',
        'symbol-sort-key': ['get', 'scalerank'],
        'text-padding': 3,
      },
      paint: {
        'text-color': '#111111',
        'text-halo-color': 'rgba(255,255,255,0.9)',
        'text-halo-width': 1.6,
      },
    });
  }
  return layers;
}

// Two strips of the terrain tiles, about 250-350 m from north to south, hold wrong values on dry land (errors of hundreds to
// thousands of metres). Per zoom: first and last bad pixel row, counted from the top of the world; no strip crosses a
// tile edge, and below zoom 7 they do not show. Found against the Copernicus DEM (README, "Terrain defects").
const TERRAIN_DEFECTS = [
  { lon: [36.0, 37.0], rows: { 7: [13620, 13620], 8: [27240, 27242], 9: [54481, 54484], 10: [108959, 108970],   // north-west Saudi Arabia, 29.03° N
    11: [217922, 217937], 12: [435850, 435868], 13: [871708, 871725], 14: [1743416, 1743452], 15: [3486830, 3486912] } },
  { lon: [50.048, 50.42], rows: { 7: [15004, 15004], 8: [30007, 30008], 9: [60014, 60018], 10: [120027, 120038],   // Hadramawt coast, 14.98° N
    11: [240058, 240072], 12: [480123, 480139], 13: [960257, 960269], 14: [1920513, 1920539], 15: [3841025, 3841077] } },
];

/** Bad pixels of a terrain tile: [first column, last column, first row, last row] per strip that touches it. */
function terrainDefects(z, x, y) {
  const col = (lon) => (lon + 180) / 360 * 2 ** z * 256 - x * 256;
  return TERRAIN_DEFECTS.filter((d) => d.rows[z]).map((d) =>
    [Math.max(0, Math.floor(col(d.lon[0]))), Math.min(255, Math.floor(col(d.lon[1]))), d.rows[z][0] - y * 256, d.rows[z][1] - y * 256])
    .filter(([c0, c1, r0, r1]) => c0 <= c1 && r0 > 0 && r1 < 255);
}

/** Replace the bad rows of a decoded tile with a straight line between the good rows above and below them. */
function repairTerrain(img, z, x, y) {
  const d = img.data, at = (c, r) => (r * img.width + c) * 4;
  for (const [c0, c1, r0, r1] of terrainDefects(z, x, y)) {
    for (let c = c0; c <= c1; c++) {
      const h = (r) => { const i = at(c, r); return d[i] * 65536 + d[i + 1] * 256 + d[i + 2]; };
      const top = h(r0 - 1), bottom = h(r1 + 1);
      for (let r = r0; r <= r1; r++) {
        const v = Math.round(top + (bottom - top) * (r - r0 + 1) / (r1 - r0 + 2)), i = at(c, r);
        d[i] = v >> 16; d[i + 1] = v >> 8 & 255; d[i + 2] = v & 255;
      }
    }
  }
  return img;
}

// The few tiles with a bad strip reach the map through getTile, which repairs them; all others load directly.
maplibregl.addProtocol('repaired', async ({ url }) => {
  const img = await getTile(...url.split('://')[1].split('/').map(Number));
  if (!img) throw new Error(`terrain tile not loaded: ${url}`);
  return { data: await createImageBitmap(img) };
});
function repairedTileRequest(url) {
  const m = /\/terrarium\/(\d+)\/(\d+)\/(\d+)\.png$/.exec(url);
  return m && terrainDefects(+m[1], +m[2], +m[3]).length ? { url: `repaired://${m[1]}/${m[2]}/${m[3]}` } : undefined;
}

const map = new maplibregl.Map({
  transformRequest: repairedTileRequest,
  container: 'map',
  style,
  bounds: PENINSULA,
  fitBoundsOptions: { padding: HOME_PADDING() },
  pitch: HOME_PITCH(),
  maxPitch: 75,
  // Right-drag (or Ctrl+drag) rotation speed: ~1/3 of MapLibre's default 0.8 deg/px.
  // Direction is unchanged (MapLibre default behaviour).
  rotateDegreesPerPixelMoved: 0.25,
  attributionControl: false,
  hash: true,
  locale: Object.fromEntries(Object.entries({
    'AttributionControl.ToggleAttribution': 'Toggle attribution', 'Map.Title': 'Map', 'Marker.Title': 'Map marker',
    'NavigationControl.ResetBearing': 'Reset bearing to north', 'NavigationControl.ZoomIn': 'Zoom in',
    'NavigationControl.ZoomOut': 'Zoom out', 'Popup.Close': 'Close popup', 'ScaleControl.Meters': 'm', 'ScaleControl.Kilometers': 'km',
  }).map(([k, v]) => [k, t(v)])),
});

map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), `top-${END}`);
// Vertical exaggeration in force (it changes with zoom in Auto mode), on the same line as the scale bar: added
// before it, so it comes after it in the DOM and floats to its left. Click: Display section.
map.addControl({
  onAdd() {
    const b = document.createElement('button');
    b.type = 'button';
    b.id = 've-chip';
    b.className = 'maplibregl-ctrl ve-chip';
    b.title = t('Vertical exaggeration of the 3D terrain (set in Display)');
    b.onclick = () => {
      const sec = document.querySelector('details.controls');
      openSection(sec);
      document.body.classList.add('panel-visible');
      sec.scrollIntoView({ block: 'nearest' });
      sec.querySelector('summary').focus({ preventScroll: true });
    };
    this.el = b;
    return b;
  },
  onRemove() { this.el.remove(); },
}, `bottom-${END}`);
map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), `bottom-${END}`);
map.addControl(new maplibregl.AttributionControl({
  compact: true,
  customAttribution: '<a href="https://maplibre.org/">MapLibre</a>',
}), `bottom-${END}`);

map.on('load', () => {
  applyExag();   // switches the 3D terrain on (see Display: vertical exaggeration)
  // The compact attribution opens expanded; start it collapsed (the (i) button opens it).
  document.querySelector('.maplibregl-ctrl-attrib.maplibregl-compact-show')?.classList.remove('maplibregl-compact-show');
});
// Sources that load later add their attribution and re-open the compact box: keep it closed until the user opens it.
let attribTouched = false;
map.on('sourcedata', () => {
  const a = document.querySelector('.maplibregl-ctrl-attrib');
  if (!a) return;
  if (!a.dataset.watch) {
    a.dataset.watch = '1';
    a.querySelector('.maplibregl-ctrl-attrib-button')?.addEventListener('click', () => { attribTouched = true; });
  }
  if (!attribTouched) a.classList.remove('maplibregl-compact-show');
});

// ---- Legend and class toggles ----
let units = {};
let labelNotes = {};   // age and lithology of Level 2 labels that differ from their GLG code
let source = {};
const enabled = new Set();

function applyClassFilter() {
  const on = ['literal', [...enabled]];
  map.setFilter('geology-fill', ['in', ['get', 'level1_class'], on]);
  map.setFilter('geology-line', ['any', ['in', ['get', 'a'], on], ['in', ['get', 'b'], on]]);
  document.querySelectorAll('#legend li').forEach((li) => {
    const on = enabled.has(li.dataset.cls);
    li.classList.toggle('off', !on);
    li.querySelector('input').checked = on;
  });
}

// The contact lines are fetched the first time the map comes near the zoom that shows them.
function loadContacts() {
  if (map.getZoom() < 7) return;
  map.off('zoom', loadContacts);
  map.getSource('contacts').setData('data/contacts.geojson');
}
map.on('load', () => { map.on('zoom', loadContacts); loadContacts(); });

// In Arabic text a left-to-right mark keeps the minus sign in front of its number.
const fmt = (v) => v.toLocaleString('en-US').replace('-', AR ? '\u200e−' : '−');

function buildLegend(classes) {
  const ul = document.getElementById('legend');
  for (const c of classes) {
    enabled.add(c.name);
    const li = document.createElement('li');
    li.dataset.cls = c.name;
    li.innerHTML =
      `<label><input type="checkbox" checked>` +
      `<span class="swatch" style="background:${c.colour}"></span>` +
      `<span class="name">${t(c.name)}</span></label>`;
    li.querySelector('input').addEventListener('change', (e) => {
      if (e.target.checked) enabled.add(c.name); else enabled.delete(c.name);
      applyClassFilter();
    });
    ul.appendChild(li);
  }
  document.getElementById('all-on').onclick = () => { classes.forEach((c) => enabled.add(c.name)); applyClassFilter(); };
  document.getElementById('all-off').onclick = () => { enabled.clear(); applyClassFilter(); };
}

const getJSON = (url) => fetch(url).then((r) => r.json());
const unitsReady = Promise.all([
  getJSON('data/units.json'),
  getJSON('data/elev_stats.json').catch(() => null),
]).then(([j, e]) => { units = j.units; labelNotes = j.labels; source = j.source; buildLegend(j.classes); if (e) buildStats(j.classes, e); });

Promise.all([unitsReady, new Promise((res) => map.once('load', res))]).then(applyClassFilter);

// ---- Elevation statistics window ----
// Box plots on a shared 0..ELEV_MAX m axis; values below 0 (low land) clip to 0.
const ELEV_MAX = 3700;
const BASEMENT = 'Precambrian basement';
const L2_FEATURES = [  // [L2 label in elev_stats.json, short name, parent L1 class]
  ['Yemen traps (Oligocene-Miocene)', 'Yemen traps', 'Cenozoic igneous rocks'],
  ['Harrats (Oligocene-Quaternary)', 'Harrats (Oligocene–Quaternary)', 'Cenozoic igneous rocks'],
  ['Alluvium and gravel', 'Alluvium and gravel', 'Neogene-Quaternary surficial deposits'],
  ['Eolian sand', 'Eolian sand', 'Neogene-Quaternary surficial deposits'],
  ['Neogene-Quaternary gravels', 'Neogene-Quaternary gravels', 'Neogene-Quaternary surficial deposits'],
  ['Sabkha', 'Sabkha', 'Neogene-Quaternary surficial deposits'],
];

function boxPlot(st, colour) {
  const c = (v) => Math.min(Math.max(v, 0), ELEV_MAX) / ELEV_MAX * 100;
  const tip = t('min {min} · p10 {p10} · median {median} · p90 {p90} · max {max} m', Object.fromEntries(['min', 'p10', 'median', 'p90', 'max'].map((k) => [k, fmt(st[k])])));
  return `<div class="strack" title="${tip}">` +
    `<span class="whisk" style="left:${c(st.min)}%;width:${c(st.max) - c(st.min)}%"></span>` +
    `<span class="box" style="left:${c(st.p10)}%;width:${c(st.p90) - c(st.p10)}%;background:${colour}"></span>` +
    `<span class="med" style="left:${c(st.median)}%"></span></div>`;
}

function chart(rows) {
  const ticks = [0, 1000, 2000, 3000].map((v) =>
    `<span style="left:${v / ELEV_MAX * 100}%">${fmt(v)}${v === 3000 ? ` ${t('m')}` : ''}</span>`).join('');
  return rows.map(([name, st, colour]) =>
    `<div class="srow"><span class="slabel"><span class="sw" style="background:${colour}"></span><bdi>${esc(t(name))}</bdi></span>` +
    `${boxPlot(st, colour)}<span class="smed">${fmt(st.median)}</span></div>`).join('') +
    `<div class="srow saxis"><span></span><div class="sticks">${ticks}</div><span class="smed">${t('median')}</span></div>`;
}

function buildStats(classes, e) {
  const L1 = e.level1, L2 = e.level2 || {};
  const colour = Object.fromEntries(classes.map((c) => [c.name, c.colour]));
  const rows1 = classes.filter((c) => L1[c.name]).map((c) => [c.name, L1[c.name], c.colour])
    .sort((a, b) => b[1].median - a[1].median);
  document.getElementById('stats-chart').innerHTML = chart(rows1);
  const rows2 = L2_FEATURES.filter(([k]) => L2[k]).map(([k, name, parent]) => [name, L2[k], colour[parent]])
    .sort((a, b) => b[1].median - a[1].median);
  document.getElementById('stats-chart-l2').innerHTML = chart(rows2);

  // What the numbers show: wording fixed, numbers read from elev_stats.json. Plain language, descriptive only: no
  // significance claims (neighbouring pixels are not independent). Each note: [L1 classes for the swatches, title, text].
  const V = 'Cenozoic igneous rocks', PG = 'Paleogene-Neogene sedimentary', SURF = 'Neogene-Quaternary surficial deposits';
  const m = (st) => `<b>${fmt(st.median)} ${t('m')}</b>`;
  const J = e.regional.Jurassic, TR = e.regional.Triassic, K = e.regional.Cretaceous;
  const traps = L2['Yemen traps (Oligocene-Miocene)'], sab = L2.Sabkha, sand = L2['Eolian sand'], nafud = e.regional['Eolian sand'].nafud;
  const notes = [
    [[BASEMENT, V], 'The oldest rocks and the youngest lavas share the high ground',
      'The Precambrian basement (typically {base}) and the Cenozoic igneous rocks ({ign}), nearly all of them lava, are more than half a billion years apart in age, yet they have the two highest typical elevations on the map. So age alone does not set elevation. What they share is location: most of both lies in western Arabia, which was uplifted in connection with the opening of the Red Sea. Rifting began about 30 million years ago, and much of the uplift came later.',
      { base: m(L1[BASEMENT]), ign: m(L1[V]) }],
    [[V], 'Yemen is the roof of Arabia, and lava caps much of it',
      "About 30 million years ago, huge eruptions stacked lava flow upon lava flow across Yemen. What is left of that pile, the Yemen traps, typically stands at {traps}. Its highest point here, {top} m, is on Jabal an-Nabi Shu'ayb, the highest mountain of the Arabian Peninsula. The lavas are thick, but the land beneath them was also uplifted, so the height is not due to lava alone.",
      { traps: m(traps), top: fmt(traps.max) }],
    [[BASEMENT], 'The Shield is a tilted tabletop',
      'Come from the Red Sea and the Hijaz–Asir escarpment is a wall, with a crest near 3,000 m in Asir. Come from the east and you barely notice the climb, because the top slopes gently down towards the interior until younger layers cover it. This slope goes with the Shield\'s long bar: the middle 80% of its area lies anywhere from {lo} to {hi} m. Uplift along the Red Sea margin and long erosion both shaped this surface.',
      { lo: fmt(L1[BASEMENT].p10), hi: fmt(L1[BASEMENT].p90) }],
    [['Paleozoic', 'Cretaceous', PG, SURF], 'Walk east towards the Gulf: younger rocks, mostly lower ground',
      'The layers beside the Shield lie like a stack of slightly tilted pages. Heading east, each page you step onto is younger, and usually lower: Paleozoic ({pz}), Cretaceous ({k}), Paleogene–Neogene ({pg}), and finally the loose sand and gravel on top ({surf}). The rocks are not lower because they are younger: the layers dip gently east, erosion has cut across them, and the land surface slopes the same way.',
      { pz: m(L1.Paleozoic), k: m(L1.Cretaceous), pg: m(L1[PG]), surf: m(L1[SURF]) }],
    [['Jurassic', 'Triassic'], 'The Jurassic stands higher than the older Triassic',
      'Typical elevations are {j} for the Jurassic and {tr} for the Triassic: another sign that age alone does not set elevation. Location explains part of the gap, because many Jurassic outcrops are in the Yemen highlands ({jsw}). Leave out the south-west and the Hajar Mountains and the gap shrinks to {gap} m. In central Arabia, resistant Jurassic limestone caps the Tuwaiq escarpment, the long cliff west of Riyadh, which may account for some of the rest. So may the generalized map: the Triassic is the smallest class, and its outlines are approximate.',
      { j: m(L1.Jurassic), tr: m(L1.Triassic), jsw: m(J.southwest), gap: fmt(J.rest.median - TR.rest.median) }],
    [['Cretaceous'], 'The Cretaceous leads a double life',
      'Most of it is modest, open country, typically {k}. But it also climbs to {ksw} m in the Yemen highlands and {khaj} m in the Hajar Mountains. In the Hajar, this class includes a slab of ancient ocean floor, the Semail ophiolite, that was thrust onto Arabia in the Late Cretaceous. The mountains owe their present height to later uplift and erosion.',
      { k: m(L1.Cretaceous), ksw: fmt(K.southwest.max), khaj: fmt(K.hajar.max) }],
    [[SURF], 'Salt flats hug sea level, but sand climbs',
      'Sabkhas, the salt flats of the coast and of closed inland basins, are the lowest ground here: half of their area lies below {sab}. Dune sand is less predictable. Its typical elevation is {sand}, but the sands of the An Nafud area in the north lie on a plateau at about {nafud}.',
      { sab: m(sab), sand: m(sand), nafud: m(nafud) }],
  ];
  document.getElementById('stats-notes').innerHTML = notes.map(([cls, title, text, vars]) =>
    `<li><h4><span class="note-sw" aria-hidden="true">${cls.map((c) => `<span class="sw" style="background:${colour[c]}"></span>`).join('')}</span>${t(title)}</h4><p>${t(text, vars)}</p></li>`).join('');

  const head = `<tr>${['Class', 'min', 'p10', 'median', 'p90', 'max', 'area (km²)'].map((h) => `<th>${t(h)}</th>`).join('')}</tr>`;
  const body = classes.filter((c) => L1[c.name]).map((c) => {
    const st = L1[c.name];
    return `<tr><td><span class="sw" style="background:${c.colour}"></span>${esc(t(c.name))}</td>` +
      [st.min, st.p10, st.median, st.p90, st.max, st.area_km2].map((v) => `<td>${fmt(v)}</td>`).join('') + '</tr>';
  }).join('');
  document.getElementById('stats-table').innerHTML = `<thead>${head}</thead><tbody>${body}</tbody>`;
}

// ---- Keyboard focus ----
// Focus the first of these elements that can take it: a hidden or disabled one, or one in a folded section, refuses.
// The buttons that open the panel (phone, panel folded away) and the map are the last resorts, so it is never lost.
let panelOpener = document.getElementById('panel-open');
function focusFirst(...els) {
  for (const el of [...els, panelOpener, map.getCanvas()]) {
    el?.focus();
    if (el && document.activeElement === el) return;
  }
}
// True if hiding this element would lose the focus (some browsers have already dropped it to the page by then).
// Spoken by screen readers, not shown.
const announce = (text) => { document.getElementById('live').textContent = text; };
document.getElementById('skip').onclick = () => map.getCanvas().focus();
map.getCanvas().setAttribute('aria-describedby', 'map-help');
const holdsFocus = (el) => el.contains(document.activeElement) || document.activeElement === document.body;

// ---- Windows (elevation statistics, about): open from the panel, close on ×, backdrop or Esc ----
let lastOpener = null;
// While a window is open the rest of the page is inert: Tab stays in the window.
const setInert = (w) => document.querySelectorAll('body > :not(script)').forEach((el) => { el.inert = !!w && el !== w; });
function openWin(id, opener) {
  closeWins();
  const w = document.getElementById(id);
  w.hidden = false;
  lastOpener = opener || null;
  setInert(w);
  w.querySelector('.win-close').focus();
  if (isPhone()) document.body.classList.remove('panel-visible');
}
function closeWins() {
  let was = false;
  document.querySelectorAll('.win-backdrop').forEach((w) => { if (!w.hidden) was = true; w.hidden = true; });
  if (!was) return;
  setInert(null);
  focusFirst(lastOpener);
}
document.querySelectorAll('[data-open]').forEach((b) => { b.onclick = () => openWin(b.dataset.open, b); });
document.querySelectorAll('.win-backdrop').forEach((w) => {
  w.addEventListener('click', (e) => { if (e.target === w) closeWins(); });
  w.querySelector('.win-close').onclick = closeWins;
});
// The table of values scrolls sideways on phones: a tab stop then, so the arrow keys can scroll it.
document.querySelector('.stable-wrap').addEventListener('toggle', (e) => {
  const s = e.currentTarget.querySelector('.stable-scroll');
  if (s.scrollWidth > s.clientWidth) s.tabIndex = 0; else s.removeAttribute('tabindex');
});
// Phone: the explanations under the window titles start folded, so the figures come first.
const foldHow = () => document.querySelectorAll('.win-how').forEach((d) => { d.open = !isPhone(); });
foldHow();
PHONE.addEventListener('change', foldHow);
// Esc closes one thing at a time, the topmost first: window, popup, phone panel, profile tool, card.
document.addEventListener('keydown', (e) => {
  if (e.key !== 'Escape') return;
  const popupClose = document.querySelector('.maplibregl-popup-close-button');
  if (document.querySelector('.win-backdrop:not([hidden])')) closeWins();
  else if (popupClose) { popupClose.click(); if (document.activeElement === document.body) map.getCanvas().focus(); }
  else if (isPhone() && document.body.classList.contains('panel-visible')) closePanel();
  else if (prof.on && !caption.contains(document.activeElement)) closeProfile();
  else if (!caption.hidden) { stopTour(); hideCaption(); }
});

// ---- Display: vertical exaggeration (auto by zoom, or manual) ----
const exag = document.getElementById('exag');
const exagAuto = document.getElementById('exag-auto');
const view3d = { auto: true, manual: DEFAULT_EXAG };
const times = (v) => (AR ? `\u200e${v}×\u200e` : `${v}×`);   // the marks keep × to the right of the number in Arabic
const fmtX = (v) => times(v >= 9.95 ? Math.round(v) : v.toFixed(1));
function showExag(v) {
  document.getElementById('exag-val').textContent = view3d.auto ? `${t('auto')} · ${fmtX(v)}` : fmtX(v);
  if (view3d.auto) exag.value = v;   // in Auto the slider follows the zoom
  const chip = document.getElementById('ve-chip');
  if (chip) chip.textContent = t('Vertical {x}', { x: fmtX(v) });
}
// The terrain is built once, with setTerrain. After that the factor is changed on the live terrain object: there
// it is a shader uniform and a multiplier in MapLibre's elevation queries, so it can follow the zoom frame by
// frame. setTerrain on every change would build a new terrain and a new pool of render textures each time, and
// would reset the ground level that MapLibre holds fixed during a gesture (seen as jumps).
function applyExag() {
  if (!map.getSource('dem-terrain')) return;   // style not loaded yet
  const v = view3d.auto ? autoExag(map.getZoom()) : view3d.manual;
  const t = map.terrain;
  if (!t || typeof t.exaggeration !== 'number') {
    map.setTerrain({ source: 'dem-terrain', exaggeration: v });
  } else if (Math.abs(v - t.exaggeration) > 0.003 * Math.max(v, 1)) {
    t.exaggeration = v;
    if (t.options) t.options.exaggeration = v;   // what map.getTerrain() reports
    // At rest, tell MapLibre and the markers that the terrain changed (depth buffer, flag positions).
    if (map.isMoving()) map.triggerRepaint(); else map.fire('terrain');
  }
  showExag(map.terrain?.exaggeration ?? v);
}
exag.addEventListener('input', () => {   // moving the slider takes over from Auto
  view3d.auto = false; exagAuto.checked = false;
  view3d.manual = parseFloat(exag.value);
  applyExag();
});
exagAuto.addEventListener('change', () => {
  view3d.auto = exagAuto.checked;
  if (!view3d.auto) view3d.manual = +(map.terrain?.exaggeration ?? DEFAULT_EXAG).toFixed(1);   // keep what is on screen
  applyExag();
});
map.on('zoom', () => { if (view3d.auto) applyExag(); });
map.on('moveend', applyExag);
// MapLibre seats markers (tour flags and labels, profile pins) on the terrain only when the camera moves or a
// 'terrain' event arrives. Finer terrain tiles that load after a flight move the ground under them (the
// exaggeration multiplies the shift), so flags were left beside their summits until the next movement. Fire the
// event once the map has gone idle. Not earlier: fired while tiles are still loading, every marker re-reads the
// depth buffer on each frame until the map has loaded (slow where WebGL runs in software).
let terrainStale = false;
map.on('sourcedata', (e) => { if (e.sourceId === 'dem-terrain' && e.tile) terrainStale = true; });
map.on('idle', () => {
  if (!terrainStale || !map.terrain) return;
  terrainStale = false;
  map.fire('terrain');
});

// ---- Display: relief shading strength and light direction ----
const shade = document.getElementById('shade');
const light = document.getElementById('light');
const LIGHT_FROM = ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west'];
function applyRelief() {
  const k = parseFloat(shade.value), d = parseFloat(light.value);
  document.getElementById('shade-val').textContent = `${Math.round(k * 100)}%`;
  document.getElementById('light-val').textContent = t(`from ${LIGHT_FROM[Math.round(d / 45) % 8]}`);
  if (!map.getLayer('hillshade')) return;
  map.setPaintProperty('hillshade', 'hillshade-exaggeration', shadeExpr(k));
  map.setPaintProperty('hillshade', 'hillshade-illumination-direction', lightFan(d));
}
shade.addEventListener('input', applyRelief);
light.addEventListener('input', applyRelief);

const opacity = document.getElementById('opacity');
let dimKeep = null;   // tour overview stops: L1 classes kept at full opacity, the rest faded
function setFillOpacity() {
  const v = parseFloat(opacity.value);
  if (!map.getLayer('geology-fill')) return;
  map.setPaintProperty('geology-fill', 'fill-opacity', dimKeep
    ? ['case', ['in', ['get', 'level1_class'], ['literal', dimKeep]], v, v * 0.15]
    : v);
}
opacity.addEventListener('input', () => {
  document.getElementById('opacity-val').textContent = parseFloat(opacity.value).toFixed(2);
  setFillOpacity();
});

// ---- Popups ----
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const ROAD_LAYERS = ['roads-motorway', 'roads-trunk', 'roads-primary'];

function roadText(p) {
  const parts = [p.ref, (AR && p.name_ar) || p.name_en].filter(Boolean).map((s) => `<bdi>${esc(s)}</bdi>`);
  return `${parts.join(' · ') || `<i>${t('unnamed')}</i>`} <span style="color:#5d6873">(${esc(t(p.class))})</span>`;
}

let lastPopup = null;   // polygon or plate-boundary popup

// Keyboard: with the focus on the map a crosshair marks its centre, and Enter does there what a click does.
const crosshair = document.createElement('div');
crosshair.className = 'crosshair';
map.getCanvas().after(crosshair);
const centreEvent = () => {
  const r = map.getCanvas().getBoundingClientRect();
  return new maplibregl.MapMouseEvent('click', map, new MouseEvent('click', { clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }));
};
const onMapByKey = () => map.getCanvas().matches(':focus-visible');
function pickCentre() {
  const canvas = map.getCanvas(), before = capOpener, had = lastPopup;
  capOpener = undefined;
  map.fire(centreEvent());
  if (capOpener === null) { focusCaption(canvas); return; }   // a place card opened
  capOpener = before;
  if (prof.on) return;
  if (lastPopup === had) { announce(t('No mapped geology at the centre of the map.')); return; }
  const popup = lastPopup, box = popup.getElement().querySelector('.maplibregl-popup-content');
  box.tabIndex = -1;
  box.setAttribute('role', 'group');
  box.setAttribute('aria-label', box.querySelector('h3').textContent);
  box.focus({ preventScroll: true });
  popup.once('close', () => { if (document.activeElement === document.body) canvas.focus(); });
}
map.getCanvas().addEventListener('keydown', (e) => {
  if (e.key !== 'Enter' || e.repeat) return;
  e.preventDefault();
  pickCentre();
});
// The readout follows the crosshair.
const readCentre = () => { if (onMapByKey()) updateReadout(centreEvent().lngLat); };
map.on('moveend', readCentre);
map.getCanvas().addEventListener('focus', readCentre);

const PLACE_LAYERS = ['volcs', 'sites'];
const CITY_LAYERS = ['city-dot-a', 'city-dot-b', 'city-dot-c', 'city-label-a', 'city-label-b', 'city-label-c'];
const visibleLayers = (ls) => ls.filter((l) => map.getLayer(l) && map.getLayoutProperty(l, 'visibility') !== 'none');

// contact_adjusted, set by scripts/02_geology.py
const OUTLINE_NOTE = {
  1: 'Adjusted to the terrain',
  2: 'Redrawn from terrain and satellite images',
  3: 'Approximate: traced on satellite images',
};
map.on('click', (e) => {
  if (prof.on) return;   // the profile tool takes map clicks
  const box6 = [[e.point.x - 6, e.point.y - 6], [e.point.x + 6, e.point.y + 6]];
  const place = map.queryRenderedFeatures(box6, { layers: visibleLayers(PLACE_LAYERS) })[0];
  if (place) { showPlace(place.layer.id === 'volcs' ? 'volc' : 'site', place.properties, place.geometry.coordinates); return; }
  const city = map.queryRenderedFeatures(box6, { layers: visibleLayers(CITY_LAYERS) })
    .find((f) => f.properties.capital === 1 && capitals.has(f.properties.name));
  if (city) { const f = capitals.get(city.properties.name); showPlace('cap', f.properties, f.geometry.coordinates); return; }
  const plate = map.queryRenderedFeatures(box6, { layers: visibleLayers(['plates', 'plates-conv']) })[0];
  if (plate) { plateTip(plate.properties, e.lngLat); return; }
  const geo = map.queryRenderedFeatures(e.point, { layers: ['geology-fill'] })[0];
  if (!geo) return;
  const p = geo.properties;
  const u = { ...units[p.GLG], ...(labelNotes[`${p.GLG}|${p.level2_label}`] || labelNotes[p.level2_label]) };
  // Shown: class, label, age, rock type. Codes, ID, formation names and source stay one click away.
  // Touch screens have no hover tooltip for roads, so a tap on a road names it here.
  const box = [[e.point.x - 4, e.point.y - 4], [e.point.x + 4, e.point.y + 4]];
  const road = matchMedia('(hover: none)').matches &&
    map.queryRenderedFeatures(box, { layers: ROAD_LAYERS.filter((l) => map.getLayer(l)) })[0];
  const sameText = (a, b) => [a, b].map((t) => String(t).replace(/\s*[–-]\s*/g, '-')).reduce((x, y) => x === y);
  const label = p.level2_label && !sameText(p.level2_label, u.age) ? p.level2_label : '';
  const [, rock, formations] = /^(.*?)\s*(?:\(([^()]*formations?[^()]*)\))?$/i.exec(u.lithology || '');
  const html =
    `<div class="pop geo">` +
    `<h3><span class="swatch" style="background:${esc(p.level1_colour)}"></span><span class="cls">${esc(t(p.level1_class))}</span></h3>` +
    (label ? `<p class="label">${esc(t(label))}</p>` : '') +
    content('p', 'age', u.age) +
    content('p', 'lith', rock) +
    (road ? `<p class="road">${t('Road')}: ${roadText(road.properties)}</p>` : '') +
    `<details><summary>${t('Details')}</summary><table>` +
    `<tr><th>${t('ID')}</th><td class="pid"><bdi>${esc(p.pid)}</bdi></td></tr>` +
    `<tr><th>${t('Unit')}</th><td><bdi>${esc(p.GLG)}</bdi> — ${esc(t(u.description))}</td></tr>` +
    (formations ? `<tr><th>${t('Includes')}</th>${content('td', '', formations)}</tr>` : '') +
    (p.contact_adjusted ? `<tr><th>${t('Outline')}</th><td>${t(OUTLINE_NOTE[p.contact_adjusted] || OUTLINE_NOTE[1])}</td></tr>` : '') +
    `<tr><th>${t('Source')}</th><td><a href="${esc(source.url)}" target="_blank" rel="noopener">${esc(source.short)}</a></td></tr>` +
    `</table></details></div>`;
  const popup = lastPopup = new maplibregl.Popup({ maxWidth: '280px' }).setLngLat(e.lngLat).setHTML(html).addTo(map);
  // The popup grows when the details open: let MapLibre choose its side of the point again.
  popup.getElement().querySelector('details').addEventListener('toggle', () => popup.setLngLat(e.lngLat));
});

// Road tooltip on hover (desktop) and pointer cursor over clickable geology.
const roadTip = new maplibregl.Popup({ closeButton: false, closeOnClick: false, className: 'road-tip', offset: 8 });
map.on('mousemove', (e) => {
  const layers = ROAD_LAYERS.filter((l) => map.getLayer(l));
  const box = [[e.point.x - 3, e.point.y - 3], [e.point.x + 3, e.point.y + 3]];
  const road = map.queryRenderedFeatures(box, { layers })[0];
  if (road) roadTip.setLngLat(e.lngLat).setHTML(roadText(road.properties)).addTo(map);
  else roadTip.remove();
  if (prof.on) { map.getCanvas().style.cursor = 'crosshair'; return; }
  const box6 = [[e.point.x - 6, e.point.y - 6], [e.point.x + 6, e.point.y + 6]];
  const hot = map.queryRenderedFeatures(box6, { layers: visibleLayers([...PLACE_LAYERS, 'plates', 'plates-conv']) }).length ||
    map.queryRenderedFeatures(box6, { layers: visibleLayers(CITY_LAYERS) }).some((f) => f.properties.capital === 1) ||
    map.queryRenderedFeatures(e.point, { layers: ['geology-fill'] }).length;
  map.getCanvas().style.cursor = hot ? 'pointer' : '';
});

// ---- Bookmarks and tour ----
// Captions: sentence 1 = the geology, sentence 2 = how it shows in the relief. Edit here.
const TUWAIQ = [[45.14, 20.0], [45.18, 20.25], [45.32, 20.5], [45.34, 20.75], [45.44, 21.0], [45.52, 21.25], [45.59, 21.5], [45.68, 21.75], [45.9, 22.25], [46.01, 22.5], [46.1, 22.75], [46.26, 23.0], [46.33, 23.25], [46.41, 23.5], [46.46, 23.75], [46.38, 24.0], [46.35, 24.25], [46.42, 24.5], [46.1, 24.75], [45.96, 25.0], [46.05, 25.25]];
const PLATFORM = ['Paleozoic', 'Triassic', 'Jurassic', 'Cretaceous', 'Paleogene-Neogene sedimentary'];
// A stop has either `camera` (fixed preset) or `bounds` + pitch/bearing (fitted to the screen, for overviews).
// marks.dim: L1 classes kept at full opacity; all others are faded while the stop is shown.
const STOPS = [
  {
    title: 'The Arabian Shield',
    photo: 'shield',
    bounds: [[35.0, 13.4], [46.4, 29.6]], pitch: 35, bearing: -15,
    marks: {
      areas: [['Arabian Shield', 42.4, 23.6], ['Red Sea', 37.7, 21.2], ['Arabian Platform', 46.6, 27.4]],
      dim: ['Precambrian basement'],
    },
    caption: 'The Arabian Shield is the exposed Neoproterozoic basement of the Arabian Plate: island arcs, ophiolite belts and granites accreted during the East African Orogeny and stabilized by about 550 Ma, now cropping out over some 500,000 km² along the Red Sea. ' +
      'Its surface slopes to the east, highest on the uplifted rift shoulder of the Hijaz and Asir (2,000–3,000 m) and descending eastward to a few hundred metres, where it passes beneath the sedimentary cover.',
  },
  {
    title: 'Hijaz–Asir escarpment',
    photo: 'asir',
    camera: { center: [42.6, 18.8], zoom: 8, pitch: 62, bearing: 65 },
    marks: {
      flags: [['Jabal Sawda', '~3,000 m', 42.369, 18.266]],
      areas: [['Arabian Shield', 43.0, 19.35], ['Tihamah', 41.3, 19.0]],
      lines: [['Asir escarpment', [[42.71, 18.0], [42.31, 18.25], [42.21, 18.5], [42.21, 18.75], [42.06, 19.0], [42.04, 19.25], [41.86, 19.5], [41.85, 19.75], [41.38, 20.0], [41.19, 20.25]]]],
    },
    caption: 'The Arabian Shield is Neoproterozoic crystalline basement (island-arc volcanics, metasediments and granites accreted c. 870–550 Ma), exposed by uplift and erosion, with the highest ground along the Red Sea rift flank. ' +
      'The Asir highlands reach nearly 3,000 m and fall in a steep west-facing escarpment to the Tihamah coastal plain, while the Shield surface slopes gently east beneath the sedimentary cover.',
  },
  {
    title: 'Harrat Rahat and Harrat Khaybar',
    photo: 'harrat',
    camera: { center: [39.9, 24.4], zoom: 7, pitch: 55, bearing: 0 },
    marks: {
      areas: [['Harrat Rahat', 40.1, 23.7], ['Harrat Khaybar', 40.1, 25.6]],
      focus: ['==', ['slice', ['get', 'level2_label'], 0, 7], 'Harrats'],
    },
    caption: 'Harrat Rahat and Harrat Khaybar are Cenozoic alkali-basalt lava fields erupted through the Shield along north–south vent alignments; the youngest Rahat flow, south-east of Madinah, erupted in AD 1256. ' +
      'They form broad dark lava plateaux at about 1,000–2,000 m, studded with scoria cones and domes and standing above the eroded basement around them.',
  },
  {
    title: 'The Arabian Platform',
    photo: 'platform',
    bounds: [[40.5, 17.0], [55.0, 31.0]], pitch: 45, bearing: 15,
    marks: {
      areas: [['Arabian Platform', 50.4, 23.2], ['Arabian Shield', 42.2, 22.2], ['Arabian Gulf', 51.3, 27.6]],
      lines: [['Tuwaiq escarpment', TUWAIQ]],
      dim: PLATFORM,
    },
    caption: 'The Arabian Platform is the Phanerozoic sedimentary cover that laps onto the Shield: Paleozoic to Neogene sandstones, shales and carbonates thickening to about 10 km toward the Gulf, host to the giant oil and gas fields of the region. ' +
      'The layers dip gently east and north-east and erosion has bevelled them, so successively younger units crop out eastward; the more resistant beds stand out as west-facing cuestas, and the land surface falls from about 1,000 m to sea level at the Gulf.',
  },
  {
    title: 'Tuwaiq escarpment',
    photo: 'tuwaiq',
    camera: { center: [46.4, 24.3], zoom: 8, pitch: 62, bearing: 90 },
    marks: {
      areas: [['Arabian Shield', 45.05, 23.75], ['Jurassic outcrop', 46.75, 23.6]],
      lines: [['Tuwaiq escarpment', TUWAIQ]],
      focus: ['in', ['get', 'GLG'], ['literal', ['J', 'JTr']]],
    },
    caption: 'The Tuwaiq escarpment is capped by resistant Middle–Upper Jurassic limestones (Tuwaiq Mountain and Jubaila formations) that dip gently east off the Shield; erosion of the weaker beds beneath them keeps the cliff steep. ' +
      'It is the largest of the central Arabian cuestas: a west-facing cliff several hundred metres high that arcs for about 1,000 km past Riyadh.',
  },
  {
    title: 'Rub\' al Khali',
    photo: 'rub',
    camera: { center: [51.0, 21.0], zoom: 6.5, pitch: 50, bearing: 0 },
    marks: {
      areas: [['Rub\' al Khali', 50.5, 20.4]],
    },
    caption: 'The Rub\' al Khali is the largest continuous sand sea on Earth: Quaternary eolian sand with interdune sabkhas over a thick Cenozoic basin fill. ' +
      'Its relief is made of dunes, not bedrock, with linear and star mega-dunes up to about 250 m high on a floor that falls from about 800 m in the south-west to near sea level in the north-east.',
  },
  {
    title: 'Highway 10: the straight road',
    photo: 'hwy10',
    bounds: [[48.8, 23.5], [51.7, 24.6]], pitch: 45, bearing: 0,
    marks: {
      flags: [['Haradh', '', 49.069, 24.1375], ['Al Batha', '', 51.376, 24.1379, 'left']],
      areas: [['Rub\' al Khali', 50.2, 23.6]],
      lines: [['Highway 10 · 240 km straight', [[49.0688, 24.1375], [49.2037, 24.1365], [49.2508, 24.1367], [49.6039, 24.1405], [50.2377, 24.1423], [50.2701, 24.1417], [50.9992, 24.1407], [51.3762, 24.1379]]]],
    },
    caption: 'Between Haradh and Al Batha, Highway 10 runs about 240 km without a bend or an appreciable gradient, recognized by Guinness World Records as the longest straight road in the world. ' +
      'It crosses the northern margin of the Rub\' al Khali, where Quaternary eolian sand and gravel plains (about nine-tenths of the straight section on this map) blanket nearly flat-lying Paleogene–Neogene strata, and the ground along the route has very little relief.',
  },
  {
    title: 'Hajar Mountains',
    photo: 'hajar',
    camera: { center: [57.5, 23.1], zoom: 8, pitch: 60, bearing: 180 },
    marks: {
      flags: [['Jabal Shams', '~3,000 m', 57.263, 23.237]],
      areas: [['Jabal Akhdar window', 57.65, 23.12], ['Saih Hatat window', 58.35, 23.35],
        ['Semail ophiolite', 57.95, 23.5], ['Batinah plain', 57.2, 24.0]],
      focus: ['all', ['in', ['get', 'level1_class'], ['literal', ['Paleozoic', 'Triassic', 'Jurassic']]],
        ['within', { type: 'Polygon', coordinates: [[[56.5, 22.4], [59.5, 22.4], [59.5, 24.2], [56.5, 24.2], [56.5, 22.4]]] }]],
    },
    caption: 'The Hajar Mountains expose the Semail ophiolite and Hawasina deep-water sediments thrust onto the Arabian margin in the Late Cretaceous (both kept within the Cretaceous class here), with the underlying Paleozoic–Mesozoic shelf succession exposed in the Jabal Akhdar and Saih Hatat windows. ' +
      'Cenozoic uplift, mainly from the late Eocene onward, and erosion shaped the Jabal Akhdar dome, now about 3,000 m high, and the range rises abruptly above the Batinah gravel plain and the interior foreland.',
  },
  {
    title: 'Yemen highlands and traps',
    photo: 'yemen',
    camera: { center: [44.2, 15.0], zoom: 7.5, pitch: 60, bearing: 90 },
    marks: {
      flags: [['Jabal an-Nabi Shu\'ayb', '~3,660 m', 43.973, 15.279, 'left', 46]],
      areas: [['Yemen traps', 44.6, 14.4], ['Tihamah', 43.1, 14.9]],
      focus: ['==', ['slice', ['get', 'level2_label'], 0, 11], 'Yemen traps'],
    },
    caption: 'The Yemen highlands are capped by the Oligocene–Miocene Yemen traps, flood basalts and silicic volcanics erupted c. 31–29 Ma over Jurassic–Cretaceous sediments and Precambrian basement. ' +
      'The traps cap a plateau at 2,000–3,000 m, which owes its height to regional uplift as well as to thick lavas; it is cut by deep wadis and topped by Jabal an-Nabi Shu\'ayb (c. 3,660 m, the highest point of the peninsula), which drops steeply west to the Tihamah.',
  },
  {
    title: 'Dhofar',
    photo: 'dhofar',
    camera: { center: [54.0, 17.5], zoom: 8.2, pitch: 58, bearing: 0 },
    marks: {
      flags: [['Jabal Samhan', '', 54.849, 17.178]],
      areas: [['Jabal Qara', 53.75, 17.12], ['Dhofar plateau', 54.0, 17.85]],
    },
    caption: 'Dhofar is a plateau of Paleocene–Eocene shelf limestones uplifted on the northern shoulder of the Gulf of Aden rift. ' +
      'The Qara and Samhan mountains rise in a south-facing escarpment up to about 2,000 m above the Salalah plain and slope gently north into the interior.',
  },
  {
    title: 'UAE coastal sabkhas and Musandam',
    photo: 'uae',
    camera: { center: [55.4, 25.1], zoom: 7.5, pitch: 55, bearing: 40 },
    marks: {
      flags: [['Jebel Harim', '~2,090 m', 56.234, 25.973]],
      areas: [['Abu Dhabi coastal sabkha', 53.9, 24.05], ['Musandam', 56.3, 26.2]],
      focus: ['==', ['get', 'level2_label'], 'Sabkha'],
    },
    caption: 'The Abu Dhabi coastal sabkhas are Holocene supratidal evaporite flats along the Gulf, while the Musandam peninsula exposes Mesozoic shelf carbonates folded and uplifted with the Oman mountains. ' +
      'The sabkhas are almost flat surfaces within a few metres of sea level; Musandam rises to about 2,000 m and drops straight into the sea along drowned valleys (khawrs).',
  },
];
const DWELL_MS = 4500;     // pause after each flight
const FLY_MS = 3500;       // flight duration in the tour (~8 s per stop in total)

const caption = document.getElementById('caption');
let tour = null;           // { i, timer } while the tour runs
let current = -1;          // stop on screen, -1 when none
let capOpener = null;      // button that opened the card: gets the focus back when the card closes
// Card opened from a button: the focus moves to the card. The automatic tour and clicks on the map leave it alone.
function focusCaption(opener) {
  capOpener = opener;
  caption.focus({ preventScroll: true });
}
// New text in the card. A focused link in the old text goes with it, so the focus moves to the card.
function setCapBody(html) {
  const body = caption.querySelector('.cap-body'), had = body.contains(document.activeElement);
  body.innerHTML = html;
  if (had) caption.focus({ preventScroll: true });
}
// The list entry of the card on screen.
function markCurrent(b, on) {
  b.classList.toggle('active', on);
  if (on) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current');
}

function showCaption(i) {
  const st = STOPS[i];
  current = i;
  caption.classList.remove('place');
  caption.querySelector('.cap-kicker').textContent = t('Tour');
  caption.querySelector('h3').textContent = `${i + 1}. ${t(st.title)}`;
  caption.dataset.kind = 'tour';
  setCapBody(photoFigure(tourPhotos[`tour_${st.photo}`]) + content('p', '', st.caption));
  document.querySelectorAll('.placelist button').forEach((b) => markCurrent(b, false));
  document.getElementById('cap-count').textContent = t('{i} / {n}', { i: i + 1, n: STOPS.length });
  document.getElementById('cap-prev').disabled = i === 0;
  document.getElementById('cap-next').disabled = i === STOPS.length - 1;
  caption.hidden = false;
  announce(t('Tour, stop {i} of {n}: {title}', { i: i + 1, n: STOPS.length, title: t(st.title) }));
  document.querySelectorAll('#bookmarks button').forEach((b, j) => markCurrent(b, j === i));
}
// Flags are DOM markers: they stand upright on the terrain whatever the pitch.
let flagMarkers = [];
function makeFlag(name, note, side, pole) {
  const el = document.createElement('div');
  el.className = side === 'left' ? 'flag flag-left' : 'flag';
  el.innerHTML = `<div class="flag-cloth">${esc(t(name))}${note ? `<small>${esc(t(note))}</small>` : ''}</div><div class="flag-pole"${pole ? ` style="height:${pole}px"` : ''}></div>`;
  return el;
}
// keepTour: the caller sets the tour source itself right after. Two back-to-back setData calls on the same
// GeoJSON source can leave the empty one in place (MapLibre 5.6), which hid the escarpment traces.
function clearMarks(keepTour = false) {
  flagMarkers.forEach((m) => m.remove());
  flagMarkers = [];
  if (!keepTour) map.getSource('tour')?.setData({ type: 'FeatureCollection', features: [] });
  ['focus-glow', 'focus-line'].forEach((l) => map.getLayer(l) && map.setLayoutProperty(l, 'visibility', 'none'));
  dimKeep = null;
  setFillOpacity();
}
function showMarks(i) {
  clearMarks(true);
  const mk = STOPS[i].marks || {};
  // Flag: [name, note, lon, lat, side, pole px]; side 'left' puts the cloth left of the pole and a taller pole lifts it (to keep labels clear).
  for (const [name, note, lon, lat, side, pole] of mk.flags || []) {
    const left = side === 'left';
    flagMarkers.push(new maplibregl.Marker({
      opacityWhenCovered: '1',
      element: makeFlag(name, note, side, pole), anchor: left ? 'bottom-right' : 'bottom-left', offset: [left ? 1 : -1, 0],
    })
      .setLngLat([lon, lat]).addTo(map));
  }
  // Area labels are DOM markers too, so terrain occlusion never hides them mid-tour.
  for (const [name, lon, lat] of mk.areas || []) {
    const el = document.createElement('div');
    el.className = 'area-label';
    el.textContent = t(name);
    flagMarkers.push(new maplibregl.Marker({ element: el, anchor: 'center', opacityWhenCovered: '1' })
      .setLngLat([lon, lat]).addTo(map));
  }
  const features = [
    ...(mk.lines || []).map(([name, coords]) => ({
      type: 'Feature', properties: { name: t(name) }, geometry: { type: 'LineString', coordinates: coords },
    })),
  ];
  const fc = { type: 'FeatureCollection', features };
  map.getSource('tour').setData(fc);
  // An update made while the camera flies can be dropped (MapLibre 5.6): send it again when the flight ends.
  if (features.length) map.once('moveend', () => { if (current === i) map.getSource('tour').setData(fc); });
  if (mk.dim) { dimKeep = mk.dim; setFillOpacity(); }
  if (mk.focus) {
    for (const l of ['focus-glow', 'focus-line']) {
      map.setFilter(l, mk.focus);
      map.setLayoutProperty(l, 'visibility', 'visible');
    }
  }
}

function hideCaption() {
  const refocus = !caption.hidden && holdsFocus(caption);
  caption.hidden = true;
  current = -1;
  document.querySelectorAll('#bookmarks button, .placelist button').forEach((b) => markCurrent(b, false));
  if (refocus) focusFirst(capOpener, document.getElementById('tour-stop'));   // Play is disabled while the tour runs
}
caption.querySelector('.caption-close').onclick = hideCaption;

// Phone: the card shows its first lines; Details unfolds the photo and the full text, for the next cards too.
const capMore = document.getElementById('cap-more');
capMore.onclick = () => {
  const open = caption.classList.toggle('expanded');
  capMore.setAttribute('aria-expanded', String(open));
  caption.scrollTop = 0;
};

// Phone: the card covers the top of the map (sideways: its left), so places and tour stops are framed in the free part.
const cardBottom = () => (isSideways() ? 0 : caption.getBoundingClientRect().bottom - map.getContainer().getBoundingClientRect().top);
// Width covered beside the card, from the edge of the screen it sits at (right in Arabic).
const cardRight = () => (!isSideways() ? 0 : AR ? window.innerWidth - caption.getBoundingClientRect().left : caption.getBoundingClientRect().right);
// Middle of the free part, measured from the middle of the map: half the size of the covered part.
const belowCard = () => (isPhone() ? [(AR ? -1 : 1) * cardRight() / 2, cardBottom() / 2] : [0, 0]);

// flyTo that ends with the camera centred on the ground at its target. MapLibre 5.6 works out the ground level
// during a flight but then overwrites it with the level at the start, and leaves its updates off afterwards. From
// the home view (16x) the camera thus aimed kilometres above the ground, and places ended low or off the screen.
function flyToGround(options) {
  if (reducedMotion()) map.easeTo({ ...options, duration: 1, essential: true });   // system setting: no flights
  else map.flyTo({ ...options, essential: true });   // first: it ends a running flight, whose moveend is not ours
  map.transformCameraUpdate = () => ({ elevation: map.transform.elevation });
  map.once('moveend', () => {
    map.transformCameraUpdate = null;
    map._elevationFreeze = false;   // follow terrain tiles that load after the flight
    map.triggerRepaint();
  });
}

// Overview stops are fitted to the visible map area (leaving room for the caption).
function stopCamera(st) {
  if (st.camera) {
    // Arabic: the card is on the right, where these cameras show their labels: shift the scene to the left.
    if (!isPhone()) return AR ? { ...st.camera, offset: [-110, 0] } : st.camera;
    // Phone: these cameras were framed on a wide screen. Fit the stop's flags and labels into the free part below
    // the card, never closer than on desktop. Wide side margins: the tilted view spreads out towards the bottom.
    const m = st.marks, b = new maplibregl.LngLatBounds(st.camera.center, st.camera.center);
    (m.flags || []).forEach((f) => b.extend([f[2], f[3]]));
    (m.areas || []).forEach((a) => b.extend([a[1], a[2]]));
    const v = cardBottom() / 2 + 20, h = isSideways() ? cardRight() / 2 + 40 : 80;
    const { center, zoom } = map.cameraForBounds(b, { padding: { top: v, bottom: v, left: h, right: h }, bearing: st.camera.bearing, maxZoom: st.camera.zoom });
    return { ...st.camera, center, zoom, offset: belowCard() };
  }
  // Desktop: keep the framed area clear of the caption card (top-left, ~460 px wide).
  const padding = mirrored(isPhone() ? { top: cardBottom() + 15, bottom: 30, left: cardRight() + 10, right: isSideways() ? 60 : 10 } : { top: 60, bottom: 40, left: 500, right: 60 });
  const cam = map.cameraForBounds(st.bounds, { padding, bearing: st.bearing || 0 });
  return { ...cam, pitch: st.pitch || 0, bearing: st.bearing || 0 };
}

function goTo(i, duration) {
  hideIntro();
  showCaption(i);
  showMarks(i);
  if (isPhone()) document.body.classList.remove('panel-visible');
  // Only pass duration when set: an explicit undefined overrides MapLibre's default and yields NaN frames.
  flyToGround({ ...stopCamera(STOPS[i]), ...(duration ? { duration } : {}) });
}

function stopTour() {
  if (!tour) return;
  clearTimeout(tour.timer);
  tour = null;
  const play = document.getElementById('tour-play'), stop = document.getElementById('tour-stop'), capStop = document.getElementById('cap-stop');
  const was = document.activeElement;   // a Stop button that goes away hands the focus to its neighbour
  play.disabled = false;
  stop.disabled = true;
  capStop.hidden = true;
  if (was === stop) play.focus();
  if (was === capStop) focusFirst(document.getElementById('cap-next'), document.getElementById('cap-prev'));
}

function tourStep() {
  if (!tour) return;
  if (tour.i >= STOPS.length) { stopTour(); return; }
  const i = tour.i++;
  goTo(i, FLY_MS);
  map.once('moveend', () => { if (tour) tour.timer = setTimeout(tourStep, DWELL_MS); });
}

function startTour(e) {
  stopTour();
  tour = { i: 0, timer: null };
  document.getElementById('tour-play').disabled = true;
  document.getElementById('tour-stop').disabled = false;
  document.getElementById('cap-stop').hidden = false;
  openSection(document.querySelector('details.explore'));  // keep Stop/Home in reach in the panel too
  document.querySelector('details.tour').open = true;
  tourStep();
  if (e) focusCaption(e.currentTarget);
}

function goHome() {
  stopTour();
  showIntro();   // before the card goes: 'Take the tour' may be the button that gets the focus back
  hideCaption();
  clearMarks();
  const cam = map.cameraForBounds(PENINSULA, { padding: HOME_PADDING() });
  const home = { ...cam, pitch: HOME_PITCH(), bearing: 0, essential: true };
  if (reducedMotion()) map.easeTo({ ...home, duration: 1 }); else map.flyTo(home);
}

const bm = document.getElementById('bookmarks');
STOPS.forEach((st, i) => {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = `${i + 1}. ${t(st.title)}`;
  b.onclick = () => { stopTour(); goTo(i); focusCaption(b); };
  bm.appendChild(b);
});
document.getElementById('tour-play').onclick = startTour;
document.getElementById('tour-stop').onclick = stopTour;
document.getElementById('tour-home').onclick = goHome;
document.getElementById('cap-stop').onclick = stopTour;
// Prev / Next step through the stops by hand (and stop the automatic tour).
const step = (d) => {
  const i = current + d;
  if (i < 0 || i >= STOPS.length) return;
  stopTour();
  goTo(i);
  // At the first and last stop the button just pressed is disabled: the focus moves to the other one.
  const [prev, next] = ['cap-prev', 'cap-next'].map((id) => document.getElementById(id));
  if (prev.disabled) next.focus(); else if (next.disabled) prev.focus();
};
document.getElementById('cap-prev').onclick = () => step(-1);
document.getElementById('cap-next').onclick = () => step(1);
document.getElementById('cap-home').onclick = goHome;
// Any user drag, zoom, rotate or tilt stops the tour (programmatic flyTo has no originalEvent).
map.on('movestart', (e) => { if (e.originalEvent) stopTour(); });
// The first single notch of a mouse wheel is the exception: MapLibre 5.6 attaches the wheel event only once it
// knows the wheel type, so that zoom's movestart has no originalEvent. The wheel itself stops the tour too.
map.getCanvasContainer().addEventListener('wheel', stopTour, { passive: true });

// ---- Intro card (first view) ----
const intro = document.getElementById('intro');
function hideIntro() { intro.hidden = true; }
function showIntro() { intro.hidden = false; }
intro.querySelector('.intro-close').onclick = () => { hideIntro(); map.getCanvas().focus(); };
document.getElementById('intro-tour').onclick = startTour;

// ---- Loading message: until the geology GeoJSON is parsed and drawn ----
const loading = document.getElementById('loading');
function hideLoading() { loading.hidden = true; }
map.on('sourcedata', (e) => { if (e.sourceId === 'geology' && map.isSourceLoaded('geology')) hideLoading(); });
map.on('error', (e) => {
  if (e.sourceId === 'geology') { loading.textContent = t('Could not load the geology layer. Please reload.'); }
});

// ---- Cursor readout: geographic coordinates + elevation ----
// Elevation is decoded from the Terrarium tile under the cursor (true metres, independent of the
// exaggeration slider; MapLibre's queryTerrainElevation includes the exaggeration and uses coarse tiles).
const readout = document.getElementById('readout');
const tileCache = new Map();   // "z/x/y" -> Promise<ImageData|null>
const TILE_CACHE_MAX = 160;   // the profile tool can touch a few dozen tiles per line
const TILE_RETRY_MS = [500, 1500];   // waits before the 2nd and 3rd (last) attempt at a tile
const TILE_TIMEOUT_MS = 20_000;

/** Decoded pixels of a terrain tile, or null when it cannot be loaded. Tries again unless the server says the tile is not there. */
async function fetchTile(z, x, y) {
  for (let n = 0; ; n++) {
    let final = false;
    try {
      const r = await fetch(TERRAIN_TILES.replace('{z}', z).replace('{x}', x).replace('{y}', y), { signal: AbortSignal.timeout?.(TILE_TIMEOUT_MS) });
      if (!r.ok) {
        final = r.status >= 400 && r.status < 500 && r.status !== 408 && r.status !== 429;
        throw new Error(`terrain tile: HTTP ${r.status}`);
      }
      const img = await createImageBitmap(await r.blob());
      const c = document.createElement('canvas');
      c.width = img.width; c.height = img.height;
      const ctx = c.getContext('2d', { willReadFrequently: true });
      ctx.drawImage(img, 0, 0);
      return repairTerrain(ctx.getImageData(0, 0, c.width, c.height), z, x, y);
    } catch {
      if (final || n >= TILE_RETRY_MS.length) return null;
      await new Promise((res) => setTimeout(res, TILE_RETRY_MS[n]));
    }
  }
}

function getTile(z, x, y) {
  const key = `${z}/${x}/${y}`;
  if (tileCache.has(key)) return tileCache.get(key);
  const p = fetchTile(z, x, y);
  tileCache.set(key, p);
  p.then((img) => { if (!img && tileCache.get(key) === p) tileCache.delete(key); });   // a failure is not kept: the next request tries again
  if (tileCache.size > TILE_CACHE_MAX) tileCache.delete(tileCache.keys().next().value);
  return p;
}

/** Elevation in metres (0 and negative values are real), or null when the terrain tile is missing. */
async function elevationAt(lng, lat, zoom) {
  const z = zoom ?? Math.max(7, Math.min(12, Math.floor(map.getZoom()) + 2));
  const n = 2 ** z;
  const fx = (lng + 180) / 360 * n;
  const fy = (1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2 * n;
  const x = Math.floor(fx), y = Math.floor(fy);
  const img = await getTile(z, x, y);
  if (!img) return null;
  const px = Math.min(img.width - 1, Math.floor((fx - x) * img.width));
  const py = Math.min(img.height - 1, Math.floor((fy - y) * img.height));
  const i = (py * img.width + px) * 4;
  return img.data[i] * 256 + img.data[i + 1] + img.data[i + 2] / 256 - 32768;
}

const latText = (v) => t(v >= 0 ? '{lat}° N' : '{lat}° S', { lat: Math.abs(v).toFixed(4) });
const lonText = (v) => t(v >= 0 ? '{lon}° E' : '{lon}° W', { lon: Math.abs(v).toFixed(4) });
let readoutSeq = 0;
async function updateReadout(lngLat) {
  const seq = ++readoutSeq;
  const { lng, lat } = lngLat;
  const coords = latText(lat) + t(', ') + lonText(lng);
  readout.hidden = false;
  readout.textContent = coords;
  const h = await elevationAt(lng, lat);
  if (seq !== readoutSeq) return;  // a newer position arrived meanwhile
  readout.textContent = h == null ? coords : `${coords} · ${fmt(Math.round(h))} ${t('m')}`;
}
let readoutTimer = null;
map.on('mousemove', (e) => {
  clearTimeout(readoutTimer);
  readoutTimer = setTimeout(() => updateReadout(e.lngLat), 60);
});
map.on('click', (e) => updateReadout(e.lngLat));   // phones: tap shows the readout
map.getCanvasContainer().addEventListener('mouseleave', () => { if (!isPhone()) readout.hidden = true; });

// ---- Explore: geoheritage sites and Holocene volcanoes ----
// Lists in the panel; a click flies to the place and shows a card (like a tour stop, but outside the tour).
const KIND_LABEL = { site: 'Geoheritage site', volc: 'Holocene volcano', cap: 'Capital' };
const yearText = (y) => (y == null ? t('Holocene, date unknown') : y < 0 ? t('{y} BCE', { y: fmt(-y) }) : y < 1500 ? t('AD {y}', { y }) : `${y}`);

// Photo (Wikimedia Commons, credited with author and licence as the licences require).
function photoFigure(p) {
  if (!p || !p.photo) return '';
  const lic = p.photo_licence_url
    ? `<a href="${esc(p.photo_licence_url)}" target="_blank" rel="noopener">${esc(p.photo_licence)}</a>`
    : esc(p.photo_licence);
  return `<figure class="cap-photo"><a href="${esc(p.photo_page)}" target="_blank" rel="noopener">` +
    `<img src="${esc(p.photo)}" width="${esc(p.photo_w)}" height="${esc(p.photo_h)}" alt="${esc(t(p.photo_caption))}"></a>` +
    `<figcaption>${esc(t(p.photo_caption))}. ${t('Photo')}: <a href="${esc(p.photo_page)}" target="_blank" rel="noopener"><bdi>${esc(p.photo_author)}</bdi></a>` +
    `${p.photo_licence && p.photo_licence !== 'Used with credit' ? `${t(', ')}<bdi>${lic}</bdi>` : ''}${p.photo_via ? `${t(', ')}${t('via {source}', { source: `<bdi>${esc(p.photo_via)}</bdi>` })}` : ''} ${t('(resized)')}.</figcaption></figure>`;
}

const VOLC_MAPPED = {
  centred: (p) => (p.moved_km >= 1
    ? t('The highlighted polygons are the mapped lava field; the point sits at its centre ({km} km from the GVP reference point).', { km: fmt(p.moved_km) })
    : t('The highlighted polygons are the mapped lava field; the point sits at its centre.')),
  override: () => t('The highlighted polygon is the mapped lava field; the point marks a chain of maars and cones.'),
  traps: () => t('Lies within the Oligocene–Miocene Yemen traps on the 1:2,000,000 map; the Holocene field is not mapped separately, so the point is the GVP location.'),
  island: () => t('Red Sea island: not mapped as volcanic rock in the generalized geology.'),
  not_mapped: () => t('This small field is not mapped separately in the 1:2,000,000 geology; the point is the GVP location.'),
};

function placeBody(kind, p) {
  if (kind === 'site' || kind === 'cap') return photoFigure(p) + content('p', '', p.description);
  const facts = [t(p.type), t(p.rock), p.elev_m != null ? t('summit {h} m', { h: fmt(p.elev_m) }) : ''].filter(Boolean).map(esc).join(' · ');
  return photoFigure(p) + `<p class="cap-facts"><b>${t('Last eruption')}: ${esc(yearText(p.last_eruption))}</b><br>${facts}</p>` +
    (p.note ? content('p', '', p.note) : '') +
    (VOLC_MAPPED[p.mapped] ? `<p class="cap-src">${esc(VOLC_MAPPED[p.mapped](p))}</p>` : '') +
    `<p class="cap-src">${t('Source')}: <a href="https://volcano.si.edu/volcano.cfm?vn=${esc(p.vnum)}" target="_blank" rel="noopener"><bdi>Smithsonian GVP, volcano ${esc(p.vnum)}</bdi></a></p>`;
}

function showPlace(kind, p, coords) {
  stopTour();
  hideIntro();
  clearMarks();
  current = -1;
  caption.classList.add('place');
  caption.querySelector('.cap-kicker').textContent = kind === 'site'
    ? (p.kind === 'Geopark' ? `${t('UNESCO Global Geopark')}${p.unesco_year ? ` · ${t('designated {y}', { y: p.unesco_year })}` : ''}` : t(KIND_LABEL.site))
    : kind === 'cap' ? `${t(KIND_LABEL.cap)} · ${t(p.country)}` : t(KIND_LABEL.volc);
  caption.dataset.kind = kind;
  caption.querySelector('h3').textContent = t(p.name);
  setCapBody(placeBody(kind, p));
  capOpener = null;
  caption.hidden = false;
  document.querySelectorAll('#bookmarks button').forEach((b) => markCurrent(b, false));
  document.querySelectorAll('.placelist button').forEach((b) =>
    markCurrent(b, b.dataset.kind === kind && b.dataset.name === p.name));
  if (isPhone()) document.body.classList.remove('panel-visible');
  // Volcanoes: outline the mapped lava-field polygons and frame them (properties from map clicks arrive as JSON strings).
  const parse = (v) => (typeof v === 'string' ? JSON.parse(v) : v);
  const pids = kind === 'volc' ? parse(p.pids) || [] : [];
  const bbox = kind === 'volc' ? parse(p.bbox) : null;
  if (pids.length) {
    for (const l of ['focus-glow', 'focus-line']) {
      map.setFilter(l, ['in', ['get', 'pid'], ['literal', pids]]);
      map.setLayoutProperty(l, 'visibility', 'visible');
    }
  }
  if (bbox) {
    const padding = mirrored(isPhone() ? { top: cardBottom() + 15, bottom: 30, left: cardRight() + 20, right: isSideways() ? 60 : 20 } : { top: 60, bottom: 60, left: 520, right: 80 });
    const fit = map.cameraForBounds([[bbox[0], bbox[1]], [bbox[2], bbox[3]]], { padding, maxZoom: 11 });
    flyToGround({ ...fit, pitch: 45, bearing: 0 });
    return;
  }
  const cam = kind !== 'volc'
    ? { zoom: +p.zoom, pitch: +p.pitch, bearing: +p.bearing }
    : /field/i.test(p.type) ? { zoom: 8, pitch: 50, bearing: 0 } : { zoom: 10.5, pitch: 50, bearing: 0 };  // lava fields vs. single edifices
  flyToGround({ center: coords, ...cam, offset: belowCard() });
}

function buildPlaceList(id, kind, feats) {
  const box = document.getElementById(id);
  for (const f of feats) {
    const p = f.properties;
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.kind = kind;
    b.dataset.name = p.name;
    const tag = kind === 'cap' ? t(p.country) : kind === 'site' ? (p.kind === 'Geopark' ? t('UNESCO {y}', { y: p.unesco_year || '' }).trim() : '') : p.last_eruption == null ? t('date unknown') : yearText(p.last_eruption);
    b.innerHTML = `<span>${esc(t(p.name))}</span>${tag ? `<small>${esc(tag)}</small>` : ''}`;
    b.onclick = () => { showPlace(kind, p, f.geometry.coordinates); focusCaption(b); };
    box.appendChild(b);
  }
}
getJSON('data/geoheritage.geojson').then((g) => buildPlaceList('sites', 'site', g.features)).catch(() => {});
getJSON('data/volcanoes.geojson').then((g) => buildPlaceList('volcs', 'volc', g.features)).catch(() => {});
// Capitals: cards open from the list or from the capital squares on the map.
const capitals = new Map();
getJSON('data/capitals.geojson').then((g) => {
  g.features.forEach((f) => capitals.set(f.properties.name, f));
  buildPlaceList('caps', 'cap', g.features);
}).catch(() => {});
// Tour-stop photos (credits in data/photos.json, keyed by STOPS[i].photo).
let tourPhotos = {};
getJSON('data/photos.json').then((j) => { tourPhotos = j; if (current >= 0) showCaption(current); }).catch(() => {});

// ---- Plate boundaries: click for plates and relative velocity ----
const PLATE_CLS = { spreading: 'Spreading ridge / rift', transform: 'Transform', convergent: 'Convergent (collision or subduction)' };
function plateTip(p, lngLat) {
  lastPopup = new maplibregl.Popup({ maxWidth: '260px' }).setLngLat(lngLat).setHTML(
    `<div class="pop"><h3>${esc(p.name.split(' – ').map((s) => t(s)).join(' – '))}</h3><table>` +
    `<tr><th>${t('Type')}</th><td>${esc(t(PLATE_CLS[p.cls] || p.cls))}</td></tr>` +
    `<tr><th>${t('Rate')}</th><td>${esc(t('{v} mm/yr (relative, model)', { v: p.v_mm }))}</td></tr></table>` +
    `<div class="src" lang="en" dir="ltr">Bird (2003) PB2002 plate model.</div></div>`).addTo(map);
}

// ---- Overlay toggles ----
const OVERLAY_LAYERS = {
  sites: ['sites', 'sites-label'], volcs: ['volcs', 'volcs-label'],
  plates: ['plates', 'plates-conv', 'plates-casing'],
};
document.querySelectorAll('.toggles input[data-layer]').forEach((cb) => {
  cb.addEventListener('change', () => {
    // Sea floor: switched with its opacity. A layout change on a layer fed by a raster-dem source reloads the
    // source, and MapLibre 5.6 then leaves its tiles in the 'reloading' state (map.loaded() never true again).
    if (cb.dataset.layer === 'sea') {
      if (map.getLayer('sea-depth')) map.setPaintProperty('sea-depth', 'color-relief-opacity', cb.checked ? 1 : 0);
      return;
    }
    for (const l of OVERLAY_LAYERS[cb.dataset.layer]) {
      if (map.getLayer(l)) map.setLayoutProperty(l, 'visibility', cb.checked ? 'visible' : 'none');
    }
  });
});

// ---- View buttons: tilt (2D / 3D) and orbit ----
// Orbit turns the camera slowly around the map centre: motion parallax is the strongest cue for relief.
// It runs as chained linear easeTo legs and stops on any other camera movement (gesture, tour stop, Home).
const ORBIT_DEG_S = 6;   // one turn per minute
const orbit = { on: false, self: false, until: 0, done: false };   // done: the leg ran to its end
class ViewControl {
  onAdd() {
    const d = document.createElement('div');
    d.className = 'maplibregl-ctrl maplibregl-ctrl-group view-ctrl';
    d.innerHTML =
      `<button type="button" id="tilt-btn" title="${t('Tilt the view (3D) or look straight down (2D)')}" aria-label="${t('Switch to 2D view')}">2D</button>` +
      `<button type="button" id="orbit-btn" title="${t('Orbit around the centre of the view')}" aria-label="${t('Orbit around the centre of the view')}" aria-pressed="false">` +
      '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.6-5.9" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>' +
      '<path d="M21 3v5h-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
      `<span>${t('Orbit')}</span></button>`;
    this.el = d;
    return d;
  }
  onRemove() { this.el.remove(); }
}
map.addControl(new ViewControl(), `top-${END}`);
const tiltBtn = document.getElementById('tilt-btn');
const orbitBtn = document.getElementById('orbit-btn');

function orbitLeg(first) {
  const tilt = first && map.getPitch() < 40;   // a flat view shows no parallax: tilt it on the first leg
  const deg = tilt ? 6 : 120, ms = deg / ORBIT_DEG_S * 1000;
  orbit.until = performance.now() + ms;
  orbit.self = true;
  orbit.done = false;
  map.easeTo({ bearing: map.getBearing() + deg, ...(tilt ? { pitch: 55 } : {}), duration: ms, easing: (t) => { orbit.done = t >= 1; return t; }, essential: true });
  orbit.self = false;
}
function setOrbit(on) {
  orbit.on = on;
  orbitBtn.classList.toggle('on', on);
  orbitBtn.setAttribute('aria-pressed', String(on));
}
function startOrbit() {
  stopTour();
  setOrbit(true);
  orbitLeg(true);
}
function stopOrbit() {
  if (!orbit.on) return;
  setOrbit(false);
  map.stop();
}
orbitBtn.onclick = () => (orbit.on ? stopOrbit() : startOrbit());
// Starting a leg makes MapLibre drop a gesture that still waits for its frame, so a wheel zoom at the end of a leg
// was lost and the orbit went on. The wheel stops the orbit itself, before MapLibre sees it (capture).
map.getCanvasContainer().addEventListener('wheel', stopOrbit, { passive: true, capture: true });
map.on('movestart', () => { if (orbit.on && !orbit.self) setOrbit(false); });   // another movement took over
map.on('moveend', () => {
  if (!orbit.on || orbit.self) return;   // orbit.self: our own easeTo ending the animation it replaces
  if (!orbit.done) { setOrbit(false); return; }   // the leg was interrupted
  orbitLeg(false);
});

const showTilt = () => {
  const to = map.getPitch() < 5 ? '3D' : '2D';
  tiltBtn.textContent = to;
  tiltBtn.setAttribute('aria-label', t(`Switch to ${to} view`));
};
tiltBtn.onclick = () => {
  stopTour();
  if (orbit.on) stopOrbit();
  map.easeTo({ pitch: map.getPitch() < 5 ? 60 : 0, duration: reducedMotion() ? 1 : 800, essential: true });
};
map.on('pitchend', showTilt);
map.on('moveend', showTilt);
map.once('load', showTilt);

// ---- Elevation profile tool ----
// A map button opens a non-modal window at the bottom; click two points to draw a line. The profile is sampled
// from the Terrarium tiles (true metres) and filled with the Level 1 colour of the polygon under each sample.
const prof = { on: false, pts: [], markers: [], hover: null, data: null, run: 0, busy: false };
const profEl = document.getElementById('profile');
const PROF_N = 400;
const SEA_COLOUR = '#9cc7e6';
const NODATA_COLOUR = '#c9ced4';
const NO_ELEVATION = 'No elevation data';

class ProfileControl {
  onAdd() {
    const d = document.createElement('div');
    d.className = 'maplibregl-ctrl maplibregl-ctrl-group profile-ctrl';
    d.innerHTML = `<button type="button" title="${t('Elevation profile')}" aria-label="${t('Elevation profile')}" aria-pressed="false">` +
      '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M2 19 L8 9 L12 14 L16 6 L22 19 Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>' +
      `<span>${t('Profile')}</span></button>`;
    d.querySelector('button').onclick = (e) => (prof.on ? closeProfile() : openProfile(e.detail === 0));   // detail 0: pressed by key
    this.el = d;
    return d;
  }
  onRemove() { this.el.remove(); }
}
map.addControl(new ProfileControl(), `top-${END}`);

const haversineKm = (a, b) => {
  const r = Math.PI / 180, dLat = (b[1] - a[1]) * r, dLon = (b[0] - a[0]) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(dLon / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(h));
};

// Point-in-polygon lookup on the geology GeoJSON (fetched once; the browser has it cached already).
let geoIndex = null;
function loadGeoIndex() {
  if (!geoIndex) {
    geoIndex = getJSON('data/geology.geojson').then((g) => g.features.map((f) => {
      const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
      let x0 = 180, y0 = 90, x1 = -180, y1 = -90;
      for (const pl of polys) for (const [x, y] of pl[0]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
      return { p: f.properties, polys, bb: [x0, y0, x1, y1] };
    })).catch((e) => { geoIndex = null; throw e; });   // not kept, so that Retry loads it again
  }
  return geoIndex;
}
function inRing(x, y, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function geologyAt(idx, x, y) {
  for (const f of idx) {
    const b = f.bb;
    if (x < b[0] || x > b[2] || y < b[1] || y > b[3]) continue;
    for (const pl of f.polys) {
      if (inRing(x, y, pl[0]) && !pl.slice(1).some((h) => inRing(x, y, h))) return f.p;
    }
  }
  return null;
}

// What to do next, for the way the map is being used.
const pickHint = (which) => t(onMapByKey() ? `Move the map so that the crosshair is on the ${which} point, then press Enter.`
  : `${matchMedia('(hover: none)').matches ? 'Tap' : 'Click'} the ${which} point on the map.`);
function setHint(text) {
  const h = document.getElementById('prof-hint');
  h.textContent = text;
  h.hidden = !text;
}
/** Warning line with the Retry button; an empty text hides it, and a focus on the button moves to the window. */
function setProfileWarning(text) {
  const w = document.getElementById('prof-warn'), had = w.contains(document.activeElement);
  document.getElementById('prof-warn-text').textContent = text;
  w.hidden = !text;
  if (had && !text) profEl.focus({ preventScroll: true });
}
// By key the focus goes to the map, where the points are picked at the crosshair; otherwise to the window.
function openProfile(byKey = false) {
  closeWins();
  stopTour();
  hideIntro();
  prof.on = true;
  profEl.hidden = false;
  document.body.classList.add('profiling');
  const btn = document.querySelector('.profile-ctrl button');
  btn.classList.add('on');
  btn.setAttribute('aria-pressed', 'true');
  if (isPhone()) document.body.classList.remove('panel-visible');
  prof.byKey = byKey;
  if (byKey) map.getCanvas().focus(); else profEl.focus({ preventScroll: true });
  resetProfile();
  if (byKey) announce(`${t('Elevation profile')}. ${pickHint('start')}`);
}
function resetProfile() {
  prof.run++;   // a profile still being sampled is dropped
  prof.busy = false;
  setProfileWarning('');
  prof.pts = [];
  prof.data = null;
  prof.markers.forEach((m) => m.remove());
  prof.markers = [];
  prof.hover?.remove();
  prof.hover = null;
  map.getSource('profile')?.setData({ type: 'FeatureCollection', features: [] });
  document.getElementById('prof-chart').innerHTML = '';
  document.getElementById('prof-legend').innerHTML = '';
  document.getElementById('prof-info').textContent = '';
  const again = document.getElementById('prof-new'), had = document.activeElement === again;
  again.hidden = true;
  if (had) { if (prof.byKey) map.getCanvas().focus(); else profEl.focus({ preventScroll: true }); }
  setHint(pickHint('start'));
}
function closeProfile() {
  const btn = document.querySelector('.profile-ctrl button'), refocus = holdsFocus(profEl) || onMapByKey();
  resetProfile();
  prof.on = false;
  profEl.hidden = true;
  document.body.classList.remove('profiling');
  btn.classList.remove('on');
  btn.setAttribute('aria-pressed', 'false');
  if (refocus) btn.focus();
  map.getCanvas().style.cursor = '';
}
document.getElementById('prof-close').onclick = closeProfile;
document.getElementById('prof-new').onclick = resetProfile;
document.getElementById('prof-retry').onclick = () => { if (!prof.busy) runProfile(); };   // loaded tiles are cached: only the missing ones are fetched

function endMarker(label) {
  const el = document.createElement('div');
  el.className = 'prof-pin';
  el.textContent = label;
  return el;
}
map.on('click', (e) => {
  if (!prof.on) return;
  if (prof.pts.length === 2) resetProfile();
  const p = [e.lngLat.lng, e.lngLat.lat];
  prof.pts.push(p);
  prof.markers.push(new maplibregl.Marker({ element: endMarker(prof.pts.length === 1 ? 'A' : 'B'), opacityWhenCovered: '1' })
    .setLngLat(p).addTo(map));
  if (prof.pts.length === 1) { setHint(pickHint('end')); if (onMapByKey()) announce(`${t('Start point set.')} ${pickHint('end')}`); return; }
  map.getSource('profile').setData({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: prof.pts } });
  runProfile();
});

async function runProfile() {
  const [a, b] = prof.pts;
  const L = haversineKm(a, b);
  if (L < 0.5) { resetProfile(); setHint(`${t('Line too short.')} ${pickHint('start')}`); return; }
  const run = ++prof.run;
  prof.busy = true;
  const z = L < 25 ? 12 : L < 60 ? 11 : L < 150 ? 10 : L < 350 ? 9 : L < 800 ? 8 : 7;
  setHint(t('Sampling {n} points…', { n: PROF_N }));
  document.getElementById('prof-new').hidden = false;
  const pts = Array.from({ length: PROF_N }, (_, i) => {
    const f = i / (PROF_N - 1);
    return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, f * L];
  });
  const [idx, hs] = await Promise.all([loadGeoIndex().catch(() => null), Promise.all(pts.map(([x, y]) => elevationAt(x, y, z)))]);
  if (run !== prof.run) return;   // a new line was started meanwhile
  prof.busy = false;
  const valid = hs.filter((h) => h != null).length;
  if (!idx || !valid) {
    const text = t(idx ? 'No terrain data could be loaded for this line. Check the connection and try again.' : 'The geology layer could not be loaded. Check the connection and try again.');
    setHint('');
    setProfileWarning(text);
    announce(text);
    return;
  }
  prof.data = pts.map(([x, y, d], i) => {
    const g = geologyAt(idx, x, y);
    const h = hs[i];   // null = no terrain tile; never replaced by 0, which is a real elevation
    const sea = h != null && h < 0;
    return { x, y, d, h, cls: g ? g.level1_class : h == null ? NO_ELEVATION : sea ? 'Sea' : '', col: g ? g.level1_colour : sea ? SEA_COLOUR : NODATA_COLOUR, gl: g };
  });
  const warning = valid === PROF_N ? '' : t('Terrain data loaded for only {pct}% of the line. The gaps are not drawn, and the heights given leave them out.', { pct: Math.max(1, Math.floor(valid / PROF_N * 100)) });
  setHint('');
  setProfileWarning(warning);
  drawProfile();
  announce(`${t('Elevation profile drawn')}: ${document.getElementById('prof-info').textContent} ${warning}`.trim());
}

function niceStep(range, n) {
  const raw = range / n, p = 10 ** Math.floor(Math.log10(raw)), m = raw / p;
  return (m < 1.5 ? 1 : m < 3 ? 2 : m < 7 ? 5 : 10) * p;
}

function drawProfile() {
  const D = prof.data;
  if (!D) return;
  const box = document.getElementById('prof-chart');
  const W = Math.max(280, box.clientWidth), H = isSideways() ? 95 : isPhone() ? 130 : 180;
  const m = { l: 46, r: 10, t: 10, b: 24 };
  const pw = W - m.l - m.r, ph = H - m.t - m.b;
  const L = D[D.length - 1].d;
  const heights = D.filter((p) => p.h != null).map((p) => p.h);
  const hMin = Math.min(...heights), hMax = Math.max(...heights);
  let lo = hMin, hi = hMax;
  const pad = Math.max(20, (hi - lo) * 0.08);
  lo = lo < 0 ? lo - pad : Math.max(0, lo - pad);
  hi += pad;
  const X = (d) => m.l + d / L * pw, Y = (h) => m.t + (hi - h) / (hi - lo) * ph;
  const ve = (L * 1000 / pw) / ((hi - lo) / ph);
  // Coloured fill: one polygon per run of samples with the same colour. Samples without elevation leave a gap.
  const missing = (i) => D[i].h == null;
  let fills = '';
  let start = 0;
  for (let i = 1; i <= D.length; i++) {
    if (i === D.length || missing(i) !== missing(start) || (!missing(i) && D[i].col !== D[start].col)) {
      if (missing(start)) {
        const x0 = X(D[Math.max(0, start - 1)].d), x1 = X(D[Math.min(i, D.length - 1)].d);
        fills += `<rect class="gap" x="${x0.toFixed(1)}" y="${m.t}" width="${(x1 - x0).toFixed(1)}" height="${ph}"/>`;
        start = i;
        continue;
      }
      const seg = D.slice(start, i < D.length && !missing(i) ? i + 1 : i);
      const top = seg.map((p) => `${X(p.d).toFixed(1)},${Y(p.h).toFixed(1)}`).join(' ');
      fills += `<polygon fill="${D[start].col}" points="${X(seg[0].d).toFixed(1)},${Y(lo).toFixed(1)} ${top} ${X(seg[seg.length - 1].d).toFixed(1)},${Y(lo).toFixed(1)}"/>`;
      start = i;
    }
  }
  const line = D.map((p, i) => (missing(i) ? '' : `${i && !missing(i - 1) ? 'L' : 'M'}${X(p.d).toFixed(1)},${Y(p.h).toFixed(1)}`)).join('');
  let grid = '';
  const ys = niceStep(hi - lo, 4);
  for (let v = Math.ceil(lo / ys) * ys; v <= hi; v += ys) {
    grid += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}" class="g"/><text x="${m.l - 5}" y="${Y(v) + 3.5}" text-anchor="end">${fmt(Math.round(v) || 0)}</text>`;
  }
  const xs = niceStep(L, isPhone() ? 4 : 7);
  for (let v = 0; v <= L + 1e-9; v += xs) {
    if (X(v) > W - m.r - 24) break;   // keep clear of the "km" unit label
    grid += `<text x="${X(v)}" y="${H - 6}" text-anchor="middle">${fmt(+v.toFixed(1))}</text>`;
  }
  const sea = lo < 0 ? `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(0)}" y2="${Y(0)}" class="sea"/>` : '';
  box.innerHTML =
    `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" class="prof-svg" role="slider" tabindex="0" aria-label="${t('Position along the elevation profile')}" aria-valuemin="0" aria-valuemax="${+L.toFixed(1)}" aria-valuenow="0" aria-valuetext="${t('Arrow keys read the profile')}">` +
    `${grid}<g class="fill">${fills}</g>${sea}<path d="${line}" class="ln"/>` +
    `<text x="${W - m.r}" y="${H - 6}" text-anchor="end" class="unit">${t('km')}</text>` +
    `<text x="${m.l - 5}" y="${m.t - 1}" text-anchor="end" class="unit">${t('m')}</text>` +
    `<g class="hover" visibility="hidden"><line class="hl" y1="${m.t}" y2="${m.t + ph}"/><circle r="4"/></g>` +
    `<rect x="${m.l}" y="${m.t}" width="${pw}" height="${ph}" fill="transparent" class="hit"/></svg>`;
  document.getElementById('prof-info').textContent =
    t('{km} km · {lo} to {hi} m · vertical exaggeration ≈ {ve}', {
      km: fmt(+L.toFixed(1)), lo: fmt(Math.round(hMin)), hi: fmt(Math.round(hMax)),
      ve: times(ve >= 10 ? fmt(Math.round(ve)) : ve.toFixed(1)),
    });
  // Legend: classes crossed, in order of first appearance, with their share of the line.
  const share = new Map();
  for (const p of D) if (p.cls) share.set(p.cls, { col: p.col, n: (share.get(p.cls)?.n || 0) + 1 });
  document.getElementById('prof-legend').innerHTML = [...share].map(([c, v]) =>
    `<span><i style="background:${v.col}"></i>${esc(t(c))} <b>${Math.round(v.n / D.length * 100)}%</b></span>`).join('');
  // Hover / touch: crosshair on the chart, dot on the map.
  const svg = box.querySelector('svg'), hov = svg.querySelector('.hover');
  let at = 0;
  const show = (i) => {
    at = Math.min(D.length - 1, Math.max(0, i));
    const p = D[at];
    hov.setAttribute('visibility', 'visible');
    hov.querySelector('line').setAttribute('x1', X(p.d)); hov.querySelector('line').setAttribute('x2', X(p.d));
    const dot = hov.querySelector('circle');
    dot.setAttribute('visibility', p.h == null ? 'hidden' : 'inherit');
    if (p.h != null) { dot.setAttribute('cx', X(p.d)); dot.setAttribute('cy', Y(p.h)); }
    const height = p.h == null ? t(NO_ELEVATION) : `${fmt(Math.round(p.h))} ${t('m')}`;
    const text = `${fmt(+p.d.toFixed(1))} ${t('km')} · ${height}${p.cls === NO_ELEVATION ? '' : ` · ${t(p.cls || 'no geology mapped')}`}${p.gl?.level2_label ? ` (${t(p.gl.level2_label)})` : ''}`;
    setHint(text);
    svg.setAttribute('aria-valuenow', p.d.toFixed(1));
    svg.setAttribute('aria-valuetext', text);
    if (!prof.hover) {
      const el = document.createElement('div');
      el.className = 'prof-hover';
      prof.hover = new maplibregl.Marker({ element: el, opacityWhenCovered: '1' });
    }
    prof.hover.setLngLat([p.x, p.y]).addTo(map);
  };
  const leave = () => { hov.setAttribute('visibility', 'hidden'); prof.hover?.remove(); setHint(''); };
  const move = (ev) => show(Math.round((ev.clientX - svg.getBoundingClientRect().left - m.l) / pw * (D.length - 1)));
  const STEP = { ArrowLeft: -4, ArrowDown: -4, ArrowRight: 4, ArrowUp: 4, PageDown: -40, PageUp: 40, Home: -Infinity, End: Infinity };   // samples of 400
  svg.addEventListener('keydown', (e) => { if (e.key in STEP) { e.preventDefault(); show(at + STEP[e.key]); } });
  svg.addEventListener('focus', () => { if (svg.matches(':focus-visible')) show(at); });
  svg.addEventListener('blur', leave);
  svg.addEventListener('pointermove', move);
  svg.addEventListener('pointerdown', move);
  svg.addEventListener('pointerleave', leave);
}
window.addEventListener('resize', () => { if (prof.on && prof.data) drawProfile(); });

// ---- Stratigraphic column window ----
// Generalized outcrop succession of central/northern Arabia (top = youngest). th = approx. thickness (m),
// res = resistance to erosion (1 weak, 2 moderate, 3 escarpment-former), lith = pattern. Edit here.
const STRAT = [
  { cls: 'Neogene-Quaternary surficial deposits', period: 'Neogene–Quaternary', units: [
    { n: 'Eolian sand, sabkha and gravels', age: 'Pliocene–Holocene', lith: 'sand', th: 60, res: 1, note: 'Rub\' al Khali, Nafud and Dahna sand seas; coastal and inland sabkhas; alluvial fans' },
  ] },
  { cls: 'Paleogene-Neogene sedimentary', period: 'Paleogene–Neogene', units: [
    { n: 'Hadrukh, Dam and Hofuf fms', age: 'Miocene–Pliocene', lith: 'sand', th: 270, res: 2, note: 'Continental sandstone and marl with marine limestone (Dam)' },
    { n: 'Dammam Fm', age: 'Eocene', lith: 'lime', th: 35, res: 2, note: 'Shallow-marine limestone (Qatar, Bahrain, Al-Ahsa)' },
    { n: 'Rus Fm', age: 'Early Eocene', lith: 'anhy', th: 60, res: 1, note: 'Anhydrite, gypsum and chalky limestone' },
    { n: 'Umm er Radhuma Fm', age: 'Paleocene–Early Eocene', lith: 'lime', th: 240, res: 3, esc: 'Summan plateau', note: 'Dolomitic limestone; major aquifer' },
  ] },
  { cls: 'Cretaceous', period: 'Cretaceous', units: [
    { n: 'Aruma Fm', age: 'Late Cretaceous (Campanian–Maastrichtian)', lith: 'lime', th: 140, res: 3, esc: 'Aruma escarpment', note: 'Shallow-marine limestone' },
    { n: 'Wasia Fm', age: 'Mid-Cretaceous (Cenomanian)', lith: 'sand', th: 40, res: 1, note: 'Sandstone and shale; thickens to the Gulf' },
    { n: 'Biyadh Sandstone', age: 'Early Cretaceous (Aptian–Albian)', lith: 'sand', th: 420, res: 2, note: 'Continental to marginal-marine sandstone' },
    { n: 'Thamama Group (Sulaiy, Yamama, Buwaib)', age: 'Early Cretaceous (Berriasian–Valanginian)', lith: 'lime', th: 240, res: 2, note: 'Shelf limestones' },
  ] },
  { cls: 'Jurassic', period: 'Jurassic', units: [
    { n: 'Hith Anhydrite', age: 'Late Jurassic (Tithonian)', lith: 'anhy', th: 90, res: 1, note: 'Evaporite seal of the Arab reservoirs' },
    { n: 'Arab Fm', age: 'Late Jurassic (Kimmeridgian–Tithonian)', lith: 'mixed', th: 125, res: 2, note: 'Limestone–anhydrite cycles' },
    { n: 'Jubaila Fm', age: 'Late Jurassic (Kimmeridgian)', lith: 'lime', th: 120, res: 3, esc: 'Jubaila escarpment', note: 'Micritic limestone' },
    { n: 'Hanifa Fm', age: 'Late Jurassic (Oxfordian)', lith: 'lime', th: 115, res: 2, note: 'Limestone and calcareous shale' },
    { n: 'Tuwaiq Mountain Limestone', age: 'Middle Jurassic (Callovian)', lith: 'lime', th: 200, res: 3, esc: 'Tuwaiq escarpment', note: 'Coral–stromatoporoid limestone' },
    { n: 'Dhruma Fm', age: 'Middle Jurassic (Bajocian–Bathonian)', lith: 'mixed', th: 375, res: 2, note: 'Limestone and shale' },
    { n: 'Marrat Fm', age: 'Early Jurassic (Toarcian)', lith: 'mixed', th: 115, res: 2, note: 'Shale, limestone and sandstone' },
  ] },
  { cls: 'Triassic', period: 'Triassic', units: [
    { n: 'Minjur Sandstone', age: 'Late Triassic', lith: 'sand', th: 315, res: 2, note: 'Continental sandstone' },
    { n: 'Jilh Fm', age: 'Middle–Late Triassic', lith: 'mixed', th: 325, res: 2, note: 'Limestone, sandstone and gypsum' },
    { n: 'Sudair Shale', age: 'Early Triassic', lith: 'shale', th: 115, res: 1, note: 'Red and green shale' },
  ] },
  { cls: 'Paleozoic', period: 'Paleozoic', units: [
    { n: 'Khuff Fm', age: 'Late Permian', lith: 'lime', th: 170, res: 3, esc: 'Khuff escarpment', note: 'Shelf limestone; major gas reservoir in the subsurface' },
    { n: 'Unayzah Fm', age: 'Carboniferous–Early Permian', lith: 'sand', th: 100, res: 1, note: 'Glacial and fluvial sandstone; poorly exposed' },
    { n: 'Tawil and Jauf fms', age: 'Devonian', lith: 'mixed', th: 300, res: 2, note: 'Sandstone with limestone and shale (Jauf)' },
    { n: 'Qalibah Group (Qusaiba Shale)', age: 'Silurian', lith: 'shale', th: 600, res: 1, note: 'Graptolitic shale; main Paleozoic source rock' },
    { n: 'Qasim Fm', age: 'Ordovician', lith: 'mixed', th: 500, res: 2, note: 'Sandstone and shale, incl. Late Ordovician glacial deposits (Sarah)' },
    { n: 'Saq Sandstone', age: 'Cambrian–Ordovician', lith: 'sand', th: 600, res: 3, esc: 'cliffs (AlUla, Tabuk)', note: 'Fluvial to shallow-marine sandstone; major aquifer' },
  ] },
  { cls: 'Precambrian basement', period: 'Precambrian', units: [
    { n: 'Arabian Shield', age: 'Neoproterozoic (c. 870–550 Ma)', lith: 'base', th: 0, res: 3, note: 'Island-arc volcanic and sedimentary rocks, ophiolites, gneiss and granites' },
  ] },
];

const DARK_FILL = new Set(['Cretaceous', 'Triassic']);   // period labels in white on these

function stratSVG() {
  const colour = {};
  document.querySelectorAll('#legend li').forEach((li) => {
    colour[li.dataset.cls] = li.querySelector('.swatch').style.background;
  });
  // Phone: narrow bars and one or two short lines per unit, so the text is shown at its real size.
  const small = isPhone();
  const W = small ? 348 : 660, perX = 0, perW = small ? 24 : 118, colX = perW + (small ? 4 : 8), colW = small ? 84 : 130, txtX = colX + colW + 18;
  const mx = (x) => (AR ? W - x : x), dir = AR ? -1 : 1;
  const hOf = (u) => (u.lith === 'base' ? (small ? 46 : 62) : Math.max(small ? (u.esc ? 46 : 32) : 26, Math.round(u.th * 0.11)));
  const short = (text) => text.replace(/ \(.*\)$/, '');
  const widthOf = (u) => colW * (u.res === 3 ? 1 : u.res === 2 ? 0.8 : 0.6);
  let y = 8, body = '', per = '';
  for (const g of STRAT) {
    const y0 = y;
    const c = colour[g.cls] || '#ccc';
    for (const u of g.units) {
      const h = hOf(u), w = widthOf(u);
      const top = u.lith === 'base'
        ? `M${mx(colX)},${y + 6} q${dir * w / 8},-8 ${dir * w / 4},0 t${dir * w / 4},0 t${dir * w / 4},0 t${dir * w / 4},0 V${y + h} H${mx(colX)} Z`
        : `M${mx(colX)},${y} H${mx(colX + w)} V${y + h} H${mx(colX)} Z`;
      body += `<path d="${top}" fill="${c}" stroke="rgba(0,0,0,.45)" stroke-width="1"/>` +
        `<path d="${top}" fill="url(#p-${u.lith})" stroke="none"/>`;
      if (u.esc) body += `<text x="${mx(colX + w + 4)}" y="${y + 13}" class="esc">▲</text>`;
      const mid = y + h / 2;
      if (small) {
        const t0 = mid - (u.esc ? 10 : 3);
        body += `<text x="${mx(txtX)}" y="${t0}" class="un">${esc(short(t(u.n)))}</text>` +
          `<text x="${mx(txtX)}" y="${t0 + 13}" class="ua">${esc(short(t(u.age)))}${u.th ? ` · ${t('~{h} m', { h: fmt(u.th) })}` : ''}</text>` +
          (u.esc ? `<text x="${mx(txtX)}" y="${t0 + 26}" class="ua escn">${esc(t(u.esc))}</text>` : '');
      } else body += `<text x="${mx(txtX)}" y="${mid - (h >= 34 ? 6 : 1)}" class="un">${esc(t(u.n))}` +
        (u.th ? ` <tspan class="th">${t('~{h} m', { h: fmt(u.th) })}</tspan>` : '') + `</text>` +
        `<text x="${mx(txtX)}" y="${mid + (h >= 34 ? 8 : 11)}" class="ua">${esc(t(u.age))}${u.esc ? ` · <tspan class="escn">${esc(t(u.esc))}</tspan>` : ''}</text>` +
        (h >= 48 ? `<text x="${mx(txtX)}" y="${mid + 21}" class="un2">${esc(t(u.note))}</text>` : '');
      body += `<title>${esc(`${t(u.n)} — ${t(u.age)}. ${t(u.note)}`)}</title>`;
      y += h;
    }
    const period = t(g.period);
    const lines = period.includes('–') && y - y0 >= 40 ? period.replace('–', '–\n').split('\n') : [period];
    const px = mx(perX + perW / 2), py = (y0 + y) / 2;
    if (small) {
      per += `<rect x="${mx(perX + (AR ? perW : 0))}" y="${y0}" width="${perW}" height="${y - y0}" fill="${c}" stroke="rgba(0,0,0,.45)"/>` +
        (y - y0 >= 90 ? `<text transform="translate(${px + 4} ${py}) rotate(-90)" text-anchor="middle" class="per${DARK_FILL.has(g.cls) ? ' on-dark' : ''}">${esc(period)}</text>` : '');
    } else per += `<rect x="${mx(perX + (AR ? perW : 0))}" y="${y0}" width="${perW}" height="${y - y0}" fill="${c}" stroke="rgba(0,0,0,.45)"/>` +
      `<text x="${px}" y="${(y0 + y) / 2 + 4 - (lines.length - 1) * 6}" text-anchor="middle" class="per${DARK_FILL.has(g.cls) ? ' on-dark' : ''}">` +
      lines.map((s, k) => `<tspan x="${px}" dy="${k ? 12 : 0}">${esc(s)}</tspan>`).join('') + `</text>`;
  }
  const pat = `<defs>
    <pattern id="p-sand" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".9" fill="rgba(0,0,0,.45)"/><circle cx="6" cy="6" r=".9" fill="rgba(0,0,0,.45)"/></pattern>
    <pattern id="p-lime" width="16" height="8" patternUnits="userSpaceOnUse"><path d="M0 0H16M0 8H16M4 0V8" stroke="rgba(0,0,0,.35)" stroke-width=".8"/></pattern>
    <pattern id="p-shale" width="12" height="5" patternUnits="userSpaceOnUse"><path d="M1 2.5H7" stroke="rgba(0,0,0,.4)" stroke-width=".9"/></pattern>
    <pattern id="p-anhy" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M0 8L8 0" stroke="rgba(0,0,0,.35)" stroke-width=".8"/></pattern>
    <pattern id="p-mixed" width="16" height="10" patternUnits="userSpaceOnUse"><path d="M0 0H16M4 0V5M0 5H16" stroke="rgba(0,0,0,.33)" stroke-width=".8"/><path d="M8 7.5H13" stroke="rgba(0,0,0,.4)" stroke-width=".9"/></pattern>
    <pattern id="p-base" width="12" height="12" patternUnits="userSpaceOnUse"><path d="M3 3l3 6 3-6" fill="none" stroke="rgba(0,0,0,.4)" stroke-width=".9"/></pattern>
  </defs>`;
  return `<svg viewBox="0 0 ${W} ${y + 10}" class="strat-svg" role="img" aria-label="${t('Generalized stratigraphic column of the Arabian Platform')}">${pat}${per}${body}</svg>` +
    `<div class="strat-key"><span><i class="k-sand"></i>${t('Sandstone')}</span><span><i class="k-lime"></i>${t('Limestone / dolomite')}</span><span><i class="k-shale"></i>${t('Shale')}</span>` +
    `<span><i class="k-anhy"></i>${t('Anhydrite / gypsum')}</span><span><i class="k-mixed"></i>${t('Mixed carbonate–clastic')}</span><span><i class="k-base"></i>${t('Crystalline basement')}</span><span>${t('▲ escarpment-former')}</span></div>` +
    `<p class="strat-vol"><i style="background:${colour['Cenozoic igneous rocks'] || '#D9B400'}"></i><span>${t('<b>Cenozoic volcanics</b> are not part of the layered platform succession: the Yemen traps (flood basalts and silicic volcanics, c. 31–29 Ma) cap the Yemen highlands, and the harrats (alkali basalt fields, Miocene–Holocene) lie directly on the Shield.')}</span></p>`;
}
document.querySelector('[data-open="strat-win"]').addEventListener('click', () => {
  const box = document.getElementById('strat-col');
  box.innerHTML = stratSVG();   // drawn for the current screen width
});

// ---- Phone panel toggle ----
// Phone: one section open at a time, so every heading stays within a short scroll.
const panel = document.getElementById('panel');
const sections = [...document.querySelectorAll('.sec')];
function openSection(sec) {
  if (isPhone()) sections.forEach((s) => { if (s !== sec) s.open = false; });
  sec.open = true;
}
sections.forEach((s) => s.querySelector('summary').addEventListener('click', () => {
  if (!isPhone() || s.open) return;   // about to close
  openSection(s);
  s.open = false;                     // the click itself opens it
  requestAnimationFrame(() => s.scrollIntoView({ block: 'nearest' }));
}));
if (isPhone()) openSection(document.querySelector('details.geology'));
function closePanel() {
  const refocus = holdsFocus(panel);
  document.body.classList.remove('panel-visible');
  if (refocus) panelOpener.focus();
}
for (const [id, section] of [['panel-open', 'geology'], ['explore-open', 'explore']]) {
  const b = document.getElementById(id);
  b.onclick = () => {
    panelOpener = b;
    openSection(document.querySelector(`details.${section}`));
    document.body.classList.add('panel-visible');
    const sum = document.querySelector(`details.${section} > summary`);
    panel.scrollTop = 0;
    if (section === 'geology') { document.getElementById('panel-close').focus({ preventScroll: true }); return; }
    sum.scrollIntoView({ block: 'start' });
    sum.focus({ preventScroll: true });
  };
}
document.getElementById('panel-close').onclick = closePanel;
// Tabbing out of the open sheet folds it away, because it would cover what has the focus. Taps on the map do not.
document.addEventListener('focusin', (e) => {
  if (isPhone() && !panel.contains(e.target) && e.target.matches(':focus-visible')) document.body.classList.remove('panel-visible');
});

document.querySelectorAll('[data-lang]').forEach((b) => {
  b.hidden = b.dataset.lang === LANG;
  b.onclick = () => setLanguage(b.dataset.lang);
});

// Keep the map sized to its container when the layout changes.
window.addEventListener('resize', () => map.resize());
