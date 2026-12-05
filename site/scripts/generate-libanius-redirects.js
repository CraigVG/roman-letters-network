// Old numbers and edition numbers overlap. Only edition-qualified destinations
// are safe redirect targets. A composite citation needs a choice of letters.
const fs = require('node:fs');
const path = require('node:path');
const aliases = require('../../data/source_maps/libanius_fix/old-urls.json');

function writeRedirects(base) {
  for (const [old, slugs] of Object.entries(aliases)) {
    const hrefs = slugs.map((slug) => {
      if (!fs.existsSync(path.join(base, slug, 'index.html'))) {
        throw new Error(`Missing canonical letter ${slug} for old URL ${old}`);
      }
      return '/letters/libanius/' + slug + '/';
    });
    const dir = path.join(base, old);
    const index = path.join(dir, 'index.html');
    if (fs.existsSync(index)) throw new Error('Alias would overwrite a letter: ' + old);
    fs.mkdirSync(dir, { recursive: true });
    const title = slugs.length > 1 ? 'Letters previously printed together' : 'Letter moved';
    const links = hrefs.map((href, i) => {
      const slug = slugs[i];
      const label = slug.startsWith('f') ? 'Förster ' + slug.slice(1) : slug.replace('zambicari-2-', 'Zambicari II.');
      return `<li><a href="${href}">${label}</a></li>`;
    }).join('');
    const redirect = slugs.length === 1
      ? `<link rel="canonical" href="${hrefs[0]}"><script>location.replace("${hrefs[0]}" + location.search + location.hash)</script><meta http-equiv="refresh" content="0;url=${hrefs[0]}">`
      : '';
    fs.writeFileSync(index, `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${title} | Roman Letters</title>${redirect}</head><body data-pagefind-ignore><main><h1>${title}</h1><p>Former Libanius letter ${old}.</p><ul>${links}</ul></main></body></html>\n`);
  }
}

if (require.main === module) writeRedirects(path.resolve(__dirname, '../out/letters/libanius'));
module.exports = { writeRedirects };
