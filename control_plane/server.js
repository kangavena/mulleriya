#!/usr/bin/env node
'use strict';

const http = require('http');
const fs = require('fs');
const path = require('path');
const { execFile } = require('child_process');

const PORT = Number(process.env.PORT || 3177);
const ROOT_DIR = path.resolve(__dirname, '..');
const DATA_FILE = path.join(__dirname, 'war_state.json');
const REPORT_FILE = path.join(__dirname, 'moderation_reports.json');
const STUDIO_HTML = path.join(__dirname, 'studio.html');
const THREE_DIR = path.join(__dirname, 'node_modules', 'three');
const MODELS_DIR = path.join(ROOT_DIR, 'godot_client', 'assets', 'models');
const SCULTA_WESTERN_DIR = path.join(ROOT_DIR, 'tools', 'sculta_western');
const SCULTA_CUSTOM_DIR = path.join(ROOT_DIR, 'tools', 'sculta_custom');
const REF_UPLOADS_DIR = path.join(ROOT_DIR, 'tools', 'ref_uploads');
const TMP_PREVIEWS_DIR = path.join(__dirname, 'tmp_previews');

for (const dir of [SCULTA_CUSTOM_DIR, REF_UPLOADS_DIR, TMP_PREVIEWS_DIR]) {
  fs.mkdirSync(dir, { recursive: true });
}

const BASE_PROVINCES = [
  { id: 'basnahira', name: 'Western (Metro Vipers)', faction: 'Metro Vipers', color: '#1E90FF', underdog_mult: 1.00, raw_points: 420, active_players: 28 },
  { id: 'dakuna', name: 'Southern (Ruhuna Raiders)', faction: 'Ruhuna Raiders', color: '#DC2626', underdog_mult: 1.08, raw_points: 380, active_players: 20 },
  { id: 'uthura', name: 'Northern (Uthura Chargers)', faction: 'Uthura Chargers', color: '#F97316', underdog_mult: 1.45, raw_points: 295, active_players: 10 },
  { id: 'madhyama', name: 'Central (Kandurata Tuskers)', faction: 'Kandurata Tuskers', color: '#9333EA', underdog_mult: 1.05, raw_points: 340, active_players: 18 },
  { id: 'wayamba', name: 'North Western (Wayamba Hawks)', faction: 'Wayamba Hawks', color: '#14B8A6', underdog_mult: 1.12, raw_points: 260, active_players: 14 },
  { id: 'uthuru_mada', name: 'North Central (Rajarata Sentinels)', faction: 'Rajarata Sentinels', color: '#D97706', underdog_mult: 1.31, raw_points: 245, active_players: 11 },
  { id: 'nagenahira', name: 'Eastern (Trinco Sharks)', faction: 'Trinco Sharks', color: '#06B6D4', underdog_mult: 1.16, raw_points: 255, active_players: 13 },
  { id: 'uva', name: 'Uva (Uva Falcons)', faction: 'Uva Falcons', color: '#16A34A', underdog_mult: 1.31, raw_points: 230, active_players: 10 },
  { id: 'sabaragamuwa', name: 'Sabaragamuwa (Ratna Wolves)', faction: 'Ratna Wolves', color: '#2563EB', underdog_mult: 1.10, raw_points: 275, active_players: 15 },
];

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.bin': 'application/octet-stream',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
};

function loadState() {
  try {
    if (fs.existsSync(DATA_FILE)) {
      return JSON.parse(fs.readFileSync(DATA_FILE, 'utf8'));
    }
  } catch (_) {}
  return { season: 1, updated_at: new Date().toISOString(), provinces: BASE_PROVINCES };
}

function saveState(state) {
  state.updated_at = new Date().toISOString();
  fs.writeFileSync(DATA_FILE, JSON.stringify(state, null, 2));
}

function computeStandings(state) {
  return state.provinces
    .map((p) => {
      const denom = Math.pow(Math.max(1, Number(p.active_players || 1)), 0.85);
      const war_score = Number(((Number(p.raw_points || 0) / denom) * Number(p.underdog_mult || 1)).toFixed(2));
      return { ...p, war_score };
    })
    .sort((a, b) => b.war_score - a.war_score);
}

let warState = loadState();
if (!fs.existsSync(DATA_FILE)) saveState(warState);

function sendJson(res, status, payload) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end(JSON.stringify(payload));
}

function safeServeFile(res, baseDir, relPath, cacheControl = 'no-store') {
  const cleanRel = decodeURIComponent(relPath).replace(/^\/+/, '');
  const resolved = path.resolve(baseDir, cleanRel);
  if (resolved !== baseDir && !resolved.startsWith(baseDir + path.sep)) {
    sendJson(res, 403, { error: 'Forbidden' });
    return;
  }
  fs.stat(resolved, (err, st) => {
    if (err || !st.isFile()) {
      sendJson(res, 404, { error: 'File not found' });
      return;
    }
    const ext = path.extname(resolved).toLowerCase();
    const mime = MIME_TYPES[ext] || 'application/octet-stream';
    res.writeHead(200, {
      'Content-Type': mime,
      'Content-Length': st.size,
      'Cache-Control': cacheControl,
    });
    fs.createReadStream(resolved).pipe(res);
  });
}

function readJsonBody(req, maxBytes = 16 * 1024 * 1024) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (chunk) => {
      size += chunk.length;
      if (size > maxBytes) {
        req.destroy();
        reject(new Error('Payload too large'));
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => {
      try {
        const raw = Buffer.concat(chunks).toString('utf8');
        resolve(JSON.parse(raw || '{}'));
      } catch (e) {
        reject(new Error('Invalid JSON'));
      }
    });
    req.on('error', reject);
  });
}

function findScultaFile(name) {
  const safe = name.replace(/[^a-zA-Z0-9_-]/g, '');
  if (!safe) return null;
  for (const dir of [SCULTA_CUSTOM_DIR, SCULTA_WESTERN_DIR]) {
    const candidate = path.join(dir, `${safe}.sculta`);
    if (fs.existsSync(candidate)) return { path: candidate, sourceDir: path.basename(dir) };
  }
  return null;
}

const WESTERN_MODELS = new Set([
  'lotus_tower', 'colombo_skyline', 'nelum_pokuna', 'town_hall',
  'independence_hall', 'kotuwa_fort_building', 'galle_face_promenade',
  'gangaramaya_lake', 'kelaniya_vihara', 'kalutara_bodhiya',
  'port_terminal', 'airfield_hangar',
]);

const MAIN_CHAR_MODELS = new Set([
  'kolam_character', 'tactical_character_template', 'henry_soldier', 'soldier_cc0', 'soldier',
]);

const VEHICLE_MODELS = new Set(['tuktuk', 'express_bus', 'trail_bike', 'c130_plane', 'parachute']);
const WEAPON_MODELS = new Set(['t56_rifle', 'pistol', 'sniper_awm', 'grenade']);
const PROP_MODELS = new Set([
  'coconut_palm', 'palmyra_palm', 'tropical_tree', 'tea_bush', 'coastal_rock',
  'rock_boulder_dry', 'road_guardrail', 'sandbag_wall', 'loot_crate',
  'airdrop_crate', 'outpost_flag', 'pickup_ammo', 'pickup_armor', 'pickup_medkit',
]);

function categorizeModel(baseName, relPath) {
  if (MAIN_CHAR_MODELS.has(baseName)) return 'Main Characters';
  if (WESTERN_MODELS.has(baseName)) return 'Western Province';
  if (VEHICLE_MODELS.has(baseName)) return 'Vehicles & Aircraft';
  if (WEAPON_MODELS.has(baseName) || relPath.startsWith('gear/')) return 'Weapons & Gear';
  if (PROP_MODELS.has(baseName) || relPath.startsWith('cc0_rock/')) return 'Props & Nature';
  return 'Other Provinces';
}

function listModelsAndRefs() {
  const byKey = new Map();

  function addEntry(relPath, baseName, ext, sizeBytes, mtime) {
    const scultaInfo = findScultaFile(baseName);
    const key = relPath.includes('/') ? relPath.replace(/\.(glb|gltf)$/i, '') : baseName;
    const existing = byKey.get(key);
    // Prefer .glb over .gltf so no duplicate entries appear in the Studio list
    if (existing && existing.ext === 'glb' && ext === 'gltf') return;
    byKey.set(key, {
      file: path.basename(relPath),
      relPath,
      name: baseName,
      category: categorizeModel(baseName, relPath),
      ext,
      sizeBytes,
      mtime: mtime.toISOString(),
      hasSculta: Boolean(scultaInfo),
      scultaGroup: scultaInfo ? scultaInfo.sourceDir : null,
      url: `../assets/models/${relPath.split('/').map(encodeURIComponent).join('/')}?v=${Math.floor(mtime.getTime())}`,
    });
  }

  function scanDir(dir, prefix = '') {
    if (!fs.existsSync(dir)) return;
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      if (ent.isDirectory()) {
        if (ent.name === 'henry_soldier') {
          const p = path.join(dir, ent.name, 'scene.gltf');
          if (fs.existsSync(p)) {
            const st = fs.statSync(p);
            addEntry('henry_soldier/scene.gltf', 'henry_soldier', 'gltf', st.size, st.mtime);
          }
        } else if (ent.name === 'gear' || ent.name === 'cc0_rock') {
          scanDir(path.join(dir, ent.name), `${ent.name}/`);
        }
        continue;
      }
      const ext = path.extname(ent.name).toLowerCase();
      if (ext !== '.glb' && ext !== '.gltf') continue;
      const st = fs.statSync(path.join(dir, ent.name));
      const base = ent.name.slice(0, -ext.length);
      addEntry(`${prefix}${ent.name}`, base, ext.slice(1), st.size, st.mtime);
    }
  }

  scanDir(MODELS_DIR);

  // Include any .sculta templates that don't yet have an exported .glb
  for (const dir of [SCULTA_CUSTOM_DIR, SCULTA_WESTERN_DIR]) {
    if (!fs.existsSync(dir)) continue;
    for (const f of fs.readdirSync(dir)) {
      if (!f.endsWith('.sculta')) continue;
      const base = f.slice(0, -7);
      if (!byKey.has(base)) {
        byKey.set(base, {
          file: `${base}.glb`,
          relPath: `${base}.glb`,
          name: base,
          category: categorizeModel(base, base),
          ext: 'sculta-only',
          sizeBytes: 0,
          mtime: new Date().toISOString(),
          hasSculta: true,
          scultaGroup: path.basename(dir),
          url: null,
        });
      }
    }
  }

  const models = Array.from(byKey.values());
  const catOrder = ['Main Characters', 'Western Province', 'Other Provinces', 'Vehicles & Aircraft', 'Weapons & Gear', 'Props & Nature'];
  models.sort((a, b) => {
    const ca = catOrder.indexOf(a.category);
    const cb = catOrder.indexOf(b.category);
    if (ca !== cb) return ca - cb;
    if (a.name === 'kolam_character') return -1;
    if (b.name === 'kolam_character') return 1;
    return a.name.localeCompare(b.name);
  });

  const refs = [];
  if (fs.existsSync(REF_UPLOADS_DIR)) {
    for (const f of fs.readdirSync(REF_UPLOADS_DIR)) {
      const ext = path.extname(f).toLowerCase();
      if (!['.png', '.jpg', '.jpeg', '.webp'].includes(ext)) continue;
      const st = fs.statSync(path.join(REF_UPLOADS_DIR, f));
      refs.push({
        filename: f,
        sizeBytes: st.size,
        mtime: st.mtime.toISOString(),
        url: `../ref_uploads/${encodeURIComponent(f)}?v=${Math.floor(st.mtimeMs)}`,
      });
    }
    refs.sort((a, b) => b.mtime.localeCompare(a.mtime));
  }

  return { models, refs, categories: catOrder };
}

function runScultaEval(scriptText, outGlbPath) {
  return new Promise((resolve) => {
    const child = execFile(
      'sculta-3d',
      ['eval', '--scene', '--out', outGlbPath, '--json', '-'],
      { timeout: 25000, maxBuffer: 4 * 1024 * 1024 },
      (err, stdout, stderr) => {
        let parsed = null;
        try {
          parsed = JSON.parse(stdout || '{}');
        } catch (_) {}
        if (err && (!parsed || !parsed.ok)) {
          resolve({
            ok: false,
            error: (parsed && parsed.text) || stderr || err.message || 'Sculta eval failed',
            raw: parsed,
          });
          return;
        }
        const parts = (parsed && parsed.parts) || {};
        let uniqueTris = 0;
        for (const p of Object.values(parts)) {
          uniqueTris += Number(p.tris || 0);
        }
        const sizeBytes = fs.existsSync(outGlbPath) ? fs.statSync(outGlbPath).size : 0;
        resolve({
          ok: true,
          elapsedMs: parsed ? parsed.elapsed_ms : null,
          partCount: Object.keys(parts).length,
          uniqueTris,
          sizeBytes,
          warnings: (parsed && parsed.warnings) || [],
          text: parsed ? parsed.text : '',
        });
      }
    );
    child.stdin.write(scriptText);
    child.stdin.end();
  });
}

const server = http.createServer(async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  const parsedUrl = new URL(req.url, 'http://127.0.0.1');
  const pathname = parsedUrl.pathname.replace(/^\/mulleriya-api/, '') || '/';

  if (req.method === 'GET' && pathname === '/health') {
    sendJson(res, 200, {
      ok: true,
      game: 'Mulleriya (Lanka 9)',
      udp_server: '157.173.110.248:27777',
      studio_enabled: true,
      season: warState.season,
      updated_at: warState.updated_at,
    });
    return;
  }

  if (req.method === 'GET' && pathname === '/war/standings') {
    sendJson(res, 200, {
      season: warState.season,
      updated_at: warState.updated_at,
      standings: computeStandings(warState),
    });
    return;
  }

  if (req.method === 'GET' && pathname === '/studio') {
    res.writeHead(302, { Location: 'studio/' });
    res.end();
    return;
  }

  if (req.method === 'GET' && (pathname === '/studio/' || pathname === '/studio/index.html')) {
    fs.readFile(STUDIO_HTML, (err, buf) => {
      if (err) {
        sendJson(res, 500, { error: 'Studio UI missing' });
        return;
      }
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
      res.end(buf);
    });
    return;
  }

  if (req.method === 'GET' && pathname.startsWith('/vendor/three/')) {
    const rel = pathname.slice('/vendor/three/'.length);
    if (!rel.startsWith('build/') && !rel.startsWith('examples/jsm/')) {
      sendJson(res, 403, { error: 'Forbidden vendor path' });
      return;
    }
    safeServeFile(res, THREE_DIR, rel, 'public, max-age=86400');
    return;
  }

  if (req.method === 'GET' && pathname.startsWith('/assets/models/')) {
    const rel = pathname.slice('/assets/models/'.length);
    safeServeFile(res, MODELS_DIR, rel, 'no-store');
    return;
  }

  if (req.method === 'GET' && pathname.startsWith('/tmp_previews/')) {
    const rel = pathname.slice('/tmp_previews/'.length);
    safeServeFile(res, TMP_PREVIEWS_DIR, rel, 'no-store');
    return;
  }

  if (req.method === 'GET' && pathname.startsWith('/ref_uploads/')) {
    const rel = pathname.slice('/ref_uploads/'.length);
    safeServeFile(res, REF_UPLOADS_DIR, rel, 'no-store');
    return;
  }

  if (req.method === 'GET' && pathname === '/api/models') {
    sendJson(res, 200, listModelsAndRefs());
    return;
  }

  if (req.method === 'GET' && pathname === '/api/sculta/source') {
    const name = String(parsedUrl.searchParams.get('name') || '');
    const found = findScultaFile(name);
    if (!found) {
      sendJson(res, 404, { error: 'Sculta source not found' });
      return;
    }
    sendJson(res, 200, {
      name,
      sourceDir: found.sourceDir,
      script: fs.readFileSync(found.path, 'utf8'),
    });
    return;
  }

  if (req.method === 'POST' && pathname === '/api/sculta/eval') {
    try {
      const body = await readJsonBody(req, 512 * 1024);
      const rawName = String(body.name || 'preview_model').replace(/[^a-zA-Z0-9_-]/g, '');
      const name = rawName || 'preview_model';
      const script = String(body.script || '');
      const save = Boolean(body.save);
      if (!script.trim()) {
        sendJson(res, 400, { ok: false, error: 'Empty Sculta script' });
        return;
      }
      const outPath = save
        ? path.join(MODELS_DIR, `${name}.glb`)
        : path.join(TMP_PREVIEWS_DIR, `${name}_preview.glb`);
      const result = await runScultaEval(script, outPath);
      if (!result.ok) {
        sendJson(res, 400, result);
        return;
      }
      if (save) {
        fs.writeFileSync(path.join(SCULTA_CUSTOM_DIR, `${name}.sculta`), script);
      }
      const url = save
        ? `../assets/models/${encodeURIComponent(name + '.glb')}?t=${Date.now()}`
        : `../tmp_previews/${encodeURIComponent(name + '_preview.glb')}?t=${Date.now()}`;
      sendJson(res, 200, { ...result, name, saved: save, url });
    } catch (e) {
      sendJson(res, 400, { ok: false, error: e.message });
    }
    return;
  }

  if (req.method === 'POST' && pathname === '/api/ref-upload') {
    try {
      const body = await readJsonBody(req, 20 * 1024 * 1024);
      const rawFilename = path.basename(String(body.filename || 'reference.png'));
      const safeName = rawFilename.replace(/[^a-zA-Z0-9._-]/g, '_');
      const ext = path.extname(safeName).toLowerCase();
      if (!['.png', '.jpg', '.jpeg', '.webp'].includes(ext)) {
        sendJson(res, 400, { ok: false, error: 'Only PNG/JPG/WebP images supported' });
        return;
      }
      const dataUrl = String(body.dataUrl || '');
      const m = dataUrl.match(/^data:image\/[a-zA-Z0-9+.-]+;base64,(.+)$/);
      if (!m) {
        sendJson(res, 400, { ok: false, error: 'Invalid base64 image data' });
        return;
      }
      const buf = Buffer.from(m[1], 'base64');
      const dest = path.join(REF_UPLOADS_DIR, safeName);
      fs.writeFileSync(dest, buf);
      sendJson(res, 200, {
        ok: true,
        filename: safeName,
        sizeBytes: buf.length,
        serverPath: dest,
        url: `../ref_uploads/${encodeURIComponent(safeName)}?t=${Date.now()}`,
      });
    } catch (e) {
      sendJson(res, 400, { ok: false, error: e.message });
    }
    return;
  }

  if (req.method === 'POST' && (pathname === '/war/score' || pathname === '/ugc/report')) {
    try {
      const data = await readJsonBody(req, 16384);
      if (pathname === '/war/score') {
        const pid = String(data.province_id || '');
        const pts = Math.max(1, Math.min(100, Number(data.points || 10)));
        const prov = warState.provinces.find((x) => x.id === pid);
        if (!prov) {
          sendJson(res, 400, { error: 'Invalid province_id' });
          return;
        }
        prov.raw_points += pts;
        saveState(warState);
        sendJson(res, 200, { ok: true, province: pid, raw_points: prov.raw_points });
      } else {
        const reports = fs.existsSync(REPORT_FILE) ? JSON.parse(fs.readFileSync(REPORT_FILE, 'utf8')) : [];
        reports.push({ at: new Date().toISOString(), target: String(data.target || '').slice(0, 32), reason: String(data.reason || '').slice(0, 120) });
        fs.writeFileSync(REPORT_FILE, JSON.stringify(reports.slice(-500), null, 2));
        sendJson(res, 200, { ok: true });
      }
    } catch (e) {
      sendJson(res, 400, { error: 'Bad JSON' });
    }
    return;
  }

  sendJson(res, 404, { error: 'Not found' });
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`[Mulleriya Control Plane + 3D Studio] Listening on 127.0.0.1:${PORT}`);
});
