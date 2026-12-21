// Serves the repo root offline and opens the game with test hooks.
// - three.js comes from tests/node_modules (no CDN), Google Fonts are stripped
// - index.html is patched to expose race internals as window.__race
// - lib/inpage.js installs a virtual clock (window.__vc) and autopilot (window.__ap)
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const TESTS = path.resolve(HERE, '..');
export const ROOT = path.resolve(TESTS, '..');
const THREE_DIR = path.join(TESTS, 'node_modules', 'three');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.css': 'text/css', '.woff2': 'font/woff2', '.mp3': 'audio/mpeg' };
const RACE_HOOK = 'function raceTick(dt){';

export function patchIndex(html) {
  html = html.replace(/https:\/\/cdn\.jsdelivr\.net\/npm\/three@[^/]+\//g, '/__three/');
  html = html.replace(/<link[^>]*fonts\.(googleapis|gstatic)\.com[^>]*>/g, '');
  if (!html.includes(RACE_HOOK)) throw new Error(`index.html no longer contains "${RACE_HOOK}"; update tests/lib/harness.mjs`);
  return html.replace(RACE_HOOK, 'window.__race={RACE,SPEC,rAdd,rRoom,rLobby,rOnHost,rBumped,rClock,rState,get G(){return G}};' + RACE_HOOK);
}

export function serve() {
  return new Promise(res => {
    const srv = http.createServer(async (req, rsp) => {
      try {
        let u = decodeURIComponent(new URL(req.url, 'http://x').pathname);
        let file = u.startsWith('/__three/') ? path.join(THREE_DIR, u.slice(9)) : path.join(ROOT, u.endsWith('/') ? u + 'index.html' : u);
        if (!file.startsWith(ROOT) && !file.startsWith(THREE_DIR)) throw 0;
        let body = await readFile(file);
        if (file === path.join(ROOT, 'index.html')) body = patchIndex(body.toString());
        rsp.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' }); rsp.end(body);
      } catch { rsp.writeHead(404); rsp.end(); }
    });
    srv.listen(0, '127.0.0.1', () => res({ srv, base: `http://127.0.0.1:${srv.address().port}/` }));
  });
}

export async function launch() {
  if (!existsSync(THREE_DIR)) throw new Error('Run `npm install` in tests/ first (needs three + playwright).');
  const opts = { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] };
  if (process.env.CHROME_PATH) opts.executablePath = process.env.CHROME_PATH;
  return chromium.launch(opts);
}

// Open the game at `query`, wait for the title screen, switch to the virtual clock.
export async function open(browser, base, query = '', { width = 900, height = 560, mobile = false } = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, isMobile: mobile, hasTouch: mobile });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error' && !/404|Failed to load resource/.test(m.text())) errors.push(m.text()); });
  await page.addInitScript({ path: path.join(HERE, 'inpage.js') });
  await page.goto(base + query);
  await page.waitForFunction("window.__wr&&window.__wr.G&&window.__wr.G.state==='title'", null, { timeout: 90000 });
  await page.evaluate('__vc.enable()');
  page.step = (n = 1, ms = 1000 / 30) => page.evaluate(([n, ms]) => { for (let i = 0; i < n; i++) __vc.step(ms) }, [n, ms]);
  page.errors = errors;
  return page;
}
