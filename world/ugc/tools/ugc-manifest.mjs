#!/usr/bin/env node
/**
 * ugc-manifest.mjs —— 生成共享清单，给机队机器核对"我们是不是同一份数据"
 * 用法：node tools/ugc-manifest.mjs
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sha = (p) => 'sha256:' + crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const j = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));

const units = j('world.units.json');
const camDigest = 'sha256:' + crypto.createHash('sha256')
  .update(JSON.stringify(units.camera, Object.keys(units.camera).sort()))
  .digest('hex');

const key = [
  'world.units.json', 'block.schema.json', 'world.layers.json',
  'contracts/ugc-package.schema.json', 'contracts/placement.schema.json', 'contracts/adoption.schema.json',
  'asset.prompts.json',
];
const files = key.filter(k => fs.existsSync(path.join(ROOT, k)))
  .map(k => ({ path: k, digest: sha(path.join(ROOT, k)) }));

const samples = fs.existsSync(path.join(ROOT, 'samples'))
  ? fs.readdirSync(path.join(ROOT, 'samples'), { withFileTypes: true }).filter(d => d.isDirectory()).map(d => d.name).sort()
  : [];

const tools = fs.readdirSync(path.join(ROOT, 'tools')).filter(f => f.endsWith('.mjs')).sort();

const out = {
  schema: 'flux.ugc-manifest/1',
  generatedAt: new Date().toISOString().replace(/\.\d+Z$/, 'Z'),
  branch: 'ugc/main',
  camera: {
    projection: units.camera.projection,
    pitchDeg: units.camera.pitchDeg,
    yawDeg: units.camera.yawDeg,
    orthoSizeM: units.camera.orthoSizeM,
    cameraDistanceM: units.camera.cameraDistanceM,
    pixelsPerMeter: units.density.pixelsPerMeter,
    ppu: units.density.unityPPU,
    cameraDigest: camDigest,
  },
  contracts: files,
  samples,
  tools,
  counts: { tools: tools.length, samples: samples.length },
  howToFetch: [
    'git fetch origin ugc/main',
    'git checkout origin/ugc/main -- world/ugc',
    'node world/ugc/tools/ugc-manifest.mjs  # 重新生成后应与本文件一致',
  ],
  rules: {
    writes: 'world/ugc/**',
    noTouch: ['silicon-earth/modules/**', 'silicon-earth/CONTRACTS/**', 'docs/**'],
    canon: 'silicon-earth (D1–D21)',
  },
};

fs.writeFileSync(path.join(ROOT, 'MANIFEST.json'), JSON.stringify(out, null, 1) + '\n', 'utf8');
console.log(`[ugc-manifest] tools=${tools.length} samples=${samples.length} camera=${camDigest.slice(0, 18)}…`);
