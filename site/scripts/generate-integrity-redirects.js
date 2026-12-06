// Historical profiles and threads consolidated by the Phase 1 corpus repair.
const fs = require('node:fs');
const path = require('node:path');
const redirects = require('../../data/source_maps/integrity_phase1/redirects.json');

const historicalThreads = require('../../data/source_maps/phase2d/historical_threads.json');

const out = path.resolve(__dirname, '../out');
// Some Phase 1 aliases lead to these threads. Restore their reader links before
// validating redirect destinations, but prefer a live thread if it returns.
for (const [oldPath, letters] of Object.entries(historicalThreads)) {
  const page = path.join(out, oldPath, 'index.html');
  if (fs.existsSync(page)) continue;
  const links = letters.map((href) => {
    const letter = fs.readFileSync(path.join(out, href, 'index.html'), 'utf8');
    const title = letter.match(/<title>([^<]+)<\/title>/)?.[1];
    if (!title) throw new Error('Missing exported title for ' + href);
    const ref = href.split('/').at(-2);
    return `<li><a href="${href}">${title.replace(/ \| Roman Letters$/, '')} (letter ${ref})</a></li>`;
  });
  fs.mkdirSync(path.dirname(page), { recursive: true });
  fs.writeFileSync(page, `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Revised correspondence | Roman Letters</title></head><body><main><h1>Revised correspondence</h1><p>The letters formerly grouped here have revised attributions. Each link opens the current letter record.</p><ul>${links.join('')}</ul></main></body></html>\n`);
}

// Fortunatus IX.16 formerly occupied 9014. A future IX.14 reader takes precedence.
const movedLetters = { '/letters/venantius_fortunatus/9014/': '/letters/venantius_fortunatus/9016/' };
const letterLabels = { '/letters/venantius_fortunatus/9014/': 'Fortunatus IX.16' };
const browse = JSON.parse(fs.readFileSync(path.join(out, 'data/letters-index.json'), 'utf8'));
for (const letter of browse.letters) {
  if (letter.c !== 'hormisdas' || !letter.k) continue;
  const match = /^(avellana|thiel)-(\d+)$/.exec(letter.k);
  if (!match) continue;
  const alias = `/letters/hormisdas/${letter.n}/`;
  movedLetters[alias] = `/letters/hormisdas/${letter.k}/`;
  letterLabels[alias] = (match[1] === 'avellana' ? 'Günther ' : 'Thiel ') + match[2];
}
for (const [oldPath, target] of Object.entries({ ...redirects, ...movedLetters })) {
  const page = path.join(out, oldPath, 'index.html');
  if (!fs.existsSync(path.join(out, target, 'index.html'))) {
    throw new Error('Missing redirect destination ' + target);
  }
  // Future corpus growth can restore a thread at its original URL.
  if (fs.existsSync(page)) continue;
  fs.mkdirSync(path.dirname(page), { recursive: true });
  const isLetter = Object.hasOwn(movedLetters, oldPath);
  const title = isLetter ? 'Letter moved' : 'Correspondence updated';
  const note = isLetter ? `This letter is ${letterLabels[oldPath]}.` : 'The historical attribution of this correspondence has been revised.';
  const label = isLetter ? `Read ${letterLabels[oldPath]}` : 'View the updated correspondence';
  fs.writeFileSync(page, `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${title} | Roman Letters</title><meta name="robots" content="noindex"><link rel="canonical" href="${target}"><script>location.replace(${JSON.stringify(target)} + location.search + location.hash)</script><meta http-equiv="refresh" content="0;url=${target}"></head><body><main><p>${note}</p><a href="${target}">${label}</a></main></body></html>\n`);
}
