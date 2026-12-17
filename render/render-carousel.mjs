// Render a Hear About AI carousel (1080x1350 JPEG slides) from a JSON spec.
//   node render/render-carousel.mjs <spec.json> <out-dir>
// Spec: { slides: [ {type:"cover", image, headline, kicker?, credit?, focus?},
//                   {label?, title, body?:[..], bullets?:[..], logos?:[{name, icon?}]},
//                   {type:"follow", text?} ] }
// *word* = accent colour, **word** = bold.
import { createRequire } from 'node:module';
import { mkdirSync, readFileSync } from 'node:fs';
import { resolve, dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const here = dirname(fileURLToPath(import.meta.url));
const [specPath, outDir] = process.argv.slice(2);
if (!specPath || !outDir) { console.error('usage: render-carousel.mjs <spec.json> <out-dir>'); process.exit(2); }
const spec = JSON.parse(readFileSync(specPath, 'utf8'));
const specDir = dirname(resolve(specPath));
const url = p => (/^(https?|file):/.test(p) ? p : pathToFileURL(p.startsWith('/') ? p : resolve(specDir, p)).href);
for (const s of spec.slides) {
  if (s.image) s.image = url(s.image);
  for (const l of s.logos || []) if (l.icon) l.icon = url(l.icon);
}
mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1350 } });
await page.goto(pathToFileURL(resolve(here, 'carousel.html')).href);
const { slides } = await page.evaluate(s => window.setup(s), spec);
const files = [];
for (let i = 0; i < slides; i++) {
  await page.evaluate(i => window.show(i), i);
  const f = join(outDir, `slide-${String(i + 1).padStart(2, '0')}.jpg`);
  await page.screenshot({ path: f, type: 'jpeg', quality: 92 });
  files.push(f);
}
await browser.close();
console.log(JSON.stringify({ slides: files }));
