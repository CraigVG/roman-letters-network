// Historical profiles and threads consolidated by the Phase 1 corpus repair.
const fs = require('node:fs');
const path = require('node:path');
const redirects = require('../../data/source_maps/integrity_phase1/redirects.json');

const out = path.resolve(__dirname, '../out');
for (const [oldPath, target] of Object.entries(redirects)) {
  const page = path.join(out, oldPath, 'index.html');
  if (!fs.existsSync(path.join(out, target, 'index.html'))) {
    throw new Error('Missing redirect destination ' + target);
  }
  // Future corpus growth can restore a thread at its original URL.
  if (fs.existsSync(page)) continue;
  fs.mkdirSync(path.dirname(page), { recursive: true });
  fs.writeFileSync(page, `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Correspondence updated | Roman Letters</title><meta name="robots" content="noindex"><link rel="canonical" href="${target}"><script>location.replace(${JSON.stringify(target)} + location.search + location.hash)</script><meta http-equiv="refresh" content="0;url=${target}"></head><body><main><p>The historical attribution of this correspondence has been revised.</p><a href="${target}">View the updated correspondence</a></main></body></html>\n`);
}
