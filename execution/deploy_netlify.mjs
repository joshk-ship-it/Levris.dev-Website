#!/usr/bin/env node
/**
 * Deploys site/ to Netlify through the Netlify API (no CLI, no packages).
 *
 *   node execution/deploy_netlify.mjs                 draft: private preview URL, live site untouched
 *   node execution/deploy_netlify.mjs --prod          publish to production (needs the user's OK)
 *   node execution/deploy_netlify.mjs --name=levris   site name used only when creating the site
 *
 * Reads NETLIFY_AUTH_TOKEN from .env. If NETLIFY_SITE_ID is empty, a new Netlify
 * site is created and its ID is written back into .env.
 * Refuses to deploy to production while the page still contains .ph placeholders.
 */
import { readFileSync, writeFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const envPath = path.join(root, '.env');
const siteDir = path.join(root, 'site');
const API = 'https://api.netlify.com/api/v1';

const args = process.argv.slice(2);
const prod = args.includes('--prod');
const siteName = (args.find((a) => a.startsWith('--name=')) || '--name=levris').split('=')[1];

function fail(msg) {
  console.error(`ERROR: ${msg}`);
  process.exit(1);
}

// ---- Config ------------------------------------------------------------------
if (!existsSync(envPath)) fail('No .env file. Copy .env.example to .env and add NETLIFY_AUTH_TOKEN.');
process.loadEnvFile(envPath);
const token = (process.env.NETLIFY_AUTH_TOKEN || '').trim();
if (!token) fail('NETLIFY_AUTH_TOKEN is empty in .env.');
let siteId = (process.env.NETLIFY_SITE_ID || '').trim();

// ---- Safety check: no unfinished content in production ---------------------------
const html = readFileSync(path.join(siteDir, 'index.html'), 'utf8');
const placeholders = (html.match(/class="ph"/g) || []).length;
if (prod && placeholders) fail(`index.html still has ${placeholders} placeholder(s) (.ph). Replace them before a production deploy.`);
if (placeholders) console.log(`Note: ${placeholders} placeholder(s) still on the page (fine for a draft).`);

// ---- Netlify API helper ----------------------------------------------------------
async function api(method, route, body, contentType = 'application/json') {
  const isBytes = body instanceof Uint8Array;
  const res = await fetch(API + route, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body != null ? { 'Content-Type': isBytes ? contentType : 'application/json' } : {}),
    },
    body: body == null ? undefined : isBytes ? body : JSON.stringify(body),
  });
  const text = await res.text();
  if (!res.ok) fail(`${method} ${route} -> ${res.status} ${res.statusText}: ${text.slice(0, 300)}`);
  return text ? JSON.parse(text) : null;
}

// ---- Collect files and their SHA1 digests ------------------------------------------
const walk = (dir) =>
  readdirSync(dir).flatMap((name) => {
    const abs = path.join(dir, name);
    return statSync(abs).isDirectory() ? walk(abs) : [abs];
  });

const files = {};             // "/path" -> sha1
const bySha = new Map();      // sha1 -> { rel, buf }
for (const abs of walk(siteDir)) {
  if (path.basename(abs).startsWith('.')) continue;   // skip hidden files
  const rel = '/' + path.relative(siteDir, abs).split(path.sep).join('/');
  const buf = readFileSync(abs);
  const sha = createHash('sha1').update(buf).digest('hex');
  files[rel] = sha;
  if (!bySha.has(sha)) bySha.set(sha, { rel, buf });
}
console.log(`Found ${Object.keys(files).length} files in site/.`);

// ---- Create the site on first run --------------------------------------------------
if (!siteId) {
  const site = await api('POST', '/sites', { name: siteName });
  siteId = site.id;
  let env = readFileSync(envPath, 'utf8');
  env = /^NETLIFY_SITE_ID=.*$/m.test(env)
    ? env.replace(/^NETLIFY_SITE_ID=.*$/m, `NETLIFY_SITE_ID=${siteId}`)
    : `${env.trimEnd()}\nNETLIFY_SITE_ID=${siteId}\n`;
  writeFileSync(envPath, env);
  console.log(`Created Netlify site "${site.name}" (${site.ssl_url || site.url}). Saved its ID to .env.`);
}

// ---- Deploy ------------------------------------------------------------------------
const deploy = await api('POST', `/sites/${siteId}/deploys`, { files, draft: !prod });
const required = deploy.required || [];
for (const sha of required) {
  const entry = bySha.get(sha);
  if (!entry) continue;
  await api('PUT', `/deploys/${deploy.id}/files${encodeURI(entry.rel)}`, entry.buf, 'application/octet-stream');
  console.log(`  uploaded ${entry.rel}`);
}
console.log(`${required.length} file(s) uploaded, ${Object.keys(files).length - required.length} unchanged.`);

let state;
for (let i = 0; i < 60; i++) {
  state = await api('GET', `/deploys/${deploy.id}`);
  if (state.state === 'ready') break;
  if (state.state === 'error') fail(`Deploy failed: ${state.error_message || 'unknown error'}`);
  await new Promise((r) => setTimeout(r, 2000));
}
if (state.state !== 'ready') fail(`Deploy still "${state.state}" after 2 minutes. Check the Netlify dashboard.`);

if (prod) {
  console.log(`DONE: live at ${state.ssl_url || state.url}`);
} else {
  console.log(`DONE: draft preview at ${state.deploy_ssl_url || state.deploy_url}`);
  console.log('The live site is unchanged. Rerun with --prod to publish (after approval).');
}
