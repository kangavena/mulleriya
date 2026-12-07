#!/usr/bin/env node
'use strict';

const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = Number(process.env.PORT || 3177);
const DATA_FILE = path.join(__dirname, 'war_state.json');
const REPORT_FILE = path.join(__dirname, 'moderation_reports.json');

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

const server = http.createServer((req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  const url = req.url.replace(/^\/mulleriya-api/, '') || '/';

  if (req.method === 'GET' && url === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      ok: true,
      game: 'Mulleriya (Lanka 9)',
      udp_server: '157.173.110.248:27777',
      season: warState.season,
      updated_at: warState.updated_at,
    }));
    return;
  }

  if (req.method === 'GET' && url === '/war/standings') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      season: warState.season,
      updated_at: warState.updated_at,
      standings: computeStandings(warState),
    }));
    return;
  }

  if (req.method === 'POST' && (url === '/war/score' || url === '/ugc/report')) {
    let body = '';
    req.on('data', (chunk) => {
      body += chunk;
      if (body.length > 16384) req.destroy();
    });
    req.on('end', () => {
      try {
        const data = JSON.parse(body || '{}');
        if (url === '/war/score') {
          const pid = String(data.province_id || '');
          const pts = Math.max(1, Math.min(100, Number(data.points || 10)));
          const prov = warState.provinces.find((x) => x.id === pid);
          if (!prov) {
            res.writeHead(400, { 'Content-Type': 'application/json' });
            res.end(JSON.stringify({ error: 'Invalid province_id' }));
            return;
          }
          prov.raw_points += pts;
          saveState(warState);
          res.writeHead(200, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ ok: true, province: pid, raw_points: prov.raw_points }));
        } else {
          const reports = fs.existsSync(REPORT_FILE) ? JSON.parse(fs.readFileSync(REPORT_FILE, 'utf8')) : [];
          reports.push({ at: new Date().toISOString(), target: String(data.target || '').slice(0, 32), reason: String(data.reason || '').slice(0, 120) });
          fs.writeFileSync(REPORT_FILE, JSON.stringify(reports.slice(-500), null, 2));
          res.writeHead(200, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ ok: true }));
        }
      } catch (e) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'Bad JSON' }));
      }
    });
    return;
  }

  res.writeHead(404, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({ error: 'Not found' }));
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`[Mulleriya Control Plane] Listening on 127.0.0.1:${PORT}`);
});
